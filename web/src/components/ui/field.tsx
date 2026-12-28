import type { ComponentProps } from "react";

export const INPUT =
  "min-h-11 w-full min-w-0 rounded-md border border-line bg-page px-3 text-base text-ink placeholder:text-quiet";

interface FieldProps extends ComponentProps<"input"> {
  label: string;
}

/** A labelled input. */
export function Field({ label, className = "", ...rest }: FieldProps) {
  return (
    <label className={`block text-sm text-quiet ${className}`}>
      {label}
      <input className={`mt-1 ${INPUT}`} {...rest} />
    </label>
  );
}
