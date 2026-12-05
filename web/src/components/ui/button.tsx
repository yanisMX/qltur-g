import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import type { ComponentProps } from "react";

import { cn } from "@/lib/utils";

// Composant shadcn/ui (copié dans le dépôt, relu comme notre code).
const buttonVariants = cva(
  "inline-flex w-fit min-h-11 items-center justify-center gap-2 rounded-xl text-base font-semibold transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variant: {
        default: "bg-primary text-primary-foreground hover:brightness-110",
        outline: "border border-line text-foreground hover:bg-surface-2",
        ghost: "hover:bg-foreground/5",
      },
      size: {
        default: "h-11 px-5",
        sm: "h-11 px-4",
        lg: "h-14 px-8 text-lg",
      },
    },
    defaultVariants: { variant: "default", size: "default" },
  },
);

type ButtonProps = ComponentProps<"button"> &
  VariantProps<typeof buttonVariants> & { asChild?: boolean };

export function Button({ className, variant, size, asChild = false, ...props }: ButtonProps) {
  const Component = asChild ? Slot : "button";
  return <Component className={cn(buttonVariants({ variant, size }), className)} {...props} />;
}
