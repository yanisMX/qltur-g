"""Adaptateur HTTP : /health, l'API des salons et des parties, puis le front (web/dist)."""

import hashlib
import os
import random
import secrets
import sqlite3
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, field_validator

from qltur_g import partie, salon, store
from qltur_g.config import Reglages
from qltur_g.db import connect, initialiser
from qltur_g.generateur import Generateur, GenerateurFactice, Refuse
from qltur_g.generateur_haiku import GenerateurHaiku, creer_client
from qltur_g.questions import Libre, Propose, Question, normaliser_theme_libre
from qltur_g.salon import Joueur, Refus

WEB_DIST = Path(__file__).resolve().parents[2] / "web" / "dist"

MAX_LIVE_ROOMS = 500
PURGE_INTERVALLE_S = 60
GENERATION_TIMEOUT_S = 90


class Join(BaseModel):
    pseudo: StrictStr


class Start(BaseModel):
    model_config = ConfigDict(strict=True)
    theme: Literal["culture", "geographie", "histoire", "drapeaux", "libre"]
    count: Literal[5, 10, 15]
    custom_theme: StrictStr | None = None

    @field_validator("count", mode="before")
    @classmethod
    def _entier(cls, v: object) -> object:
        if type(v) is not int:  # Literal accepterait 10.0
            raise ValueError("entier attendu")
        return v


class Answer(BaseModel):
    question: StrictInt
    choice: Annotated[StrictInt, Field(ge=0, le=3)]


@dataclass
class Ctx:
    room: sqlite3.Row
    me: Joueur | None
    joueurs: list[Joueur]
    etat: partie.EtatPartie | None

    @property
    def state(self) -> str:
        return self.etat.etat if self.etat else str(self.room["state"])


class _EcritureDue(Exception):
    """Une lecture sans verrou a trouvé une transition à écrire."""


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_app(
    clock: Callable[[], float] = time.time,
    generateur: Generateur | None = None,
    reglages: Reglages | None = None,
    rng: random.Random | None = None,
) -> FastAPI:
    app = FastAPI(title="qltur-g")
    reglages = reglages or Reglages.depuis_env(os.environ)
    if generateur is None:
        generateur = (
            GenerateurHaiku(creer_client(reglages), reglages)
            if reglages.api_key
            else GenerateurFactice()
        )
    rng = rng or random.SystemRandom()
    derniere_purge = float("-inf")
    with connect() as setup:
        initialiser(setup)

    @app.exception_handler(Refus)
    def refus(_: Request, exc: Refus) -> JSONResponse:
        return JSONResponse({"detail": exc.message}, status_code=exc.status)

    @app.exception_handler(sqlite3.IntegrityError)
    def conflit(_: Request, __: sqlite3.IntegrityError) -> JSONResponse:
        return JSONResponse({"detail": "Action déjà enregistrée"}, status_code=409)

    def get_db() -> Iterator[sqlite3.Connection]:
        nonlocal derniere_purge
        db = connect()
        db.execute("PRAGMA foreign_keys = ON")
        try:
            if clock() - derniere_purge >= PURGE_INTERVALLE_S:  # au plus une purge par minute
                derniere_purge = clock()
                store.purger(db, clock())
            yield db
            db.commit()
        finally:
            db.close()

    Db = Annotated[sqlite3.Connection, Depends(get_db)]
    Auth = Annotated[str | None, Header()]

    def charger(
        db: sqlite3.Connection,
        code: str,
        authorization: str | None,
        exiger: bool,
        lecture: bool = False,
    ) -> Ctx:
        """Lit le salon, applique les transitions dues (génération figée, chrono). Sous verrou.

        En `lecture`, sans verrou : lève `_EcritureDue` au lieu d'écrire."""
        now = clock()
        room = store.salon(db, code, now)
        if room is None:
            raise HTTPException(404, "Salon introuvable")
        joueurs = store.joueurs(db, code)
        me = None
        if exiger:
            token = (authorization or "").removeprefix("Bearer ").strip()
            me = store.joueur_par_jeton(db, code, _hash(token))
            if not token or me is None:
                raise HTTPException(401, "Jeton invalide")
        if (
            room["state"] == "generation"
            and now - room["generation_started_at"] > GENERATION_TIMEOUT_S
        ):
            if lecture:
                raise _EcritureDue
            store.retour_attente(db, code, "La génération a pris trop de temps, réessayez.")
            room = store.salon(db, code, now)
            assert room is not None
        etat = store.partie(db, room)
        if etat is not None:
            suivant = partie.avancer(etat, now, len(joueurs))
            if suivant != etat:
                if lecture:
                    raise _EcritureDue
                store.maj_etat(db, code, suivant)
                etat = suivant
        return Ctx(room, me, joueurs, etat)

    def ouvrir(
        db: sqlite3.Connection, code: str, authorization: str | None, exiger: bool = True
    ) -> Ctx:
        db.execute("BEGIN IMMEDIATE")  # verrou d'écriture avant de lire : pas de course
        return charger(db, code, authorization, exiger)

    def etat_salon(ctx: Ctx) -> dict[str, Any]:
        assert ctx.me is not None
        v = partie.vue(ctx.etat, ctx.me.id, ctx.joueurs, clock())
        room = ctx.room
        return {
            "code": room["code"],
            "state": ctx.state,
            "me": {"pseudo": ctx.me.pseudo, "host": salon.hote(ctx.joueurs).id == ctx.me.id},
            "settings": {
                "theme": room["theme"],
                "count": room["question_count"],
                "custom_theme": room["custom_theme"],
            },
            "message": room["message"],
            **v,
        }

    def add_player(db: sqlite3.Connection, code: str, pseudo: str, host: bool) -> dict[str, Any]:
        token = secrets.token_urlsafe(32)
        store.ajouter_joueur(db, code, pseudo, salon.cle_pseudo(pseudo), _hash(token), clock())
        return {"code": code, "token": token, "pseudo": pseudo, "host": host}

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/rooms", status_code=201)
    def create_room(body: Join, db: Db) -> dict[str, Any]:
        pseudo = salon.normaliser_pseudo(body.pseudo)
        db.execute("BEGIN IMMEDIATE")
        if store.vivants(db, clock()) >= MAX_LIVE_ROOMS:
            raise Refus("Trop de salons, réessayez plus tard", 503)
        code = salon.nouveau_code(rng)
        while store.code_pris(db, code):
            code = salon.nouveau_code(rng)
        store.creer_salon(db, code, clock())
        return add_player(db, code, pseudo, True)

    @app.post("/api/rooms/{code}/join")
    def join_room(code: str, body: Join, db: Db) -> dict[str, Any]:
        ctx = ouvrir(db, code, None, exiger=False)
        salon.verifier_entree(ctx.state, ctx.joueurs, body.pseudo)
        return add_player(db, code, salon.normaliser_pseudo(body.pseudo), False)

    @app.get("/api/rooms/{code}")
    def room_state(code: str, db: Db, authorization: Auth = None) -> dict[str, Any]:
        try:
            return etat_salon(charger(db, code, authorization, True, lecture=True))
        except _EcritureDue:
            return etat_salon(ouvrir(db, code, authorization))

    @app.post("/api/rooms/{code}/leave", status_code=204)
    def leave_room(code: str, db: Db, authorization: Auth = None) -> Response:
        ctx = ouvrir(db, code, authorization)
        assert ctx.me is not None
        store.retirer_joueur(db, code, ctx.me.id)
        return Response(status_code=204)

    @app.post("/api/rooms/{code}/start")
    def start(code: str, body: Start, db: Db, authorization: Auth = None) -> dict[str, Any]:
        ctx = ouvrir(db, code, authorization)
        assert ctx.me is not None
        if salon.hote(ctx.joueurs).id != ctx.me.id:
            raise Refus("Réservé à l'hôte", 403)
        if ctx.state not in ("attente", "classement"):
            raise Refus("Partie en cours")
        texte = None
        if body.theme == "libre":  # invalide : refusé avant tout appel au modèle (C15)
            texte = normaliser_theme_libre(body.custom_theme or "")
        debut = clock()
        if not store.reserver_generation(db, code, debut, reglages):  # avant tout appel au modèle
            raise Refus("Limite atteinte, revenez demain", 429)
        if texte is not None and not store.reserver_verification(db, debut, reglages):  # C16
            raise Refus("Limite atteinte, revenez demain", 429)  # annule aussi la partie réservée
        store.passer_en_generation(db, code, body.theme, body.count, debut, texte)
        db.commit()  # les autres joueurs voient « génération » ; l'appel suivant tient hors verrou
        questions: list[Question] = []
        echec = motif = None
        try:
            if texte is not None:
                verdict = generateur.verifier_theme(texte)
                if isinstance(verdict, Refuse):
                    motif = verdict.motif[:200]
            if motif is None:
                theme = Libre(texte) if texte is not None else Propose(body.theme)
                questions = generateur.generer(theme, body.count)
        except Exception:  # toute panne ramène à l'attente, message générique
            echec = "La génération a échoué, réessayez."
        ctx = ouvrir(db, code, authorization)
        if ctx.state != "generation" or ctx.room["generation_started_at"] != debut:
            raise Refus("La génération a expiré, réessayez.")
        if motif is not None:
            refus = f"Thème refusé : {motif}"
            store.retour_attente(db, code, refus)
            store.rendre_generation(db, code, debut)  # un thème refusé ne coûte pas de partie
            db.commit()
            raise Refus(refus, 422)
        if echec:
            store.retour_attente(db, code, echec)
            db.commit()
            raise Refus(echec, 502)
        store.nouvelle_partie(db, code, partie.demarrer(questions, clock(), rng))
        return etat_salon(charger(db, code, authorization, True))

    @app.post("/api/rooms/{code}/answer")
    def answer(code: str, body: Answer, db: Db, authorization: Auth = None) -> dict[str, bool]:
        ctx = ouvrir(db, code, authorization)
        assert ctx.me is not None
        if ctx.etat is None:
            raise Refus("Aucune question ouverte")
        etat, _ = partie.repondre(ctx.etat, ctx.me.id, body.question, body.choice, clock())
        store.ajouter_reponse(db, code, etat.reponses[-1])
        suivant = partie.avancer(etat, clock(), len(ctx.joueurs))
        if suivant != ctx.etat:
            store.maj_etat(db, code, suivant)
        return {"locked": True}

    # Le front en dernier : les routes de l'API restent prioritaires.
    if WEB_DIST.is_dir():
        app.mount("/", StaticFiles(directory=WEB_DIST, html=True), name="web")
    return app


app = create_app()
