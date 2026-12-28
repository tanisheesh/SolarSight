interface SelectProps<T extends string> {
  label: string;
  value: T;
  options: Record<T, string>;
  onChange: (value: T) => void;
  /** Put the label above, as in a form. */
  stacked?: boolean;
}

export function Select<T extends string>({
  label,
  value,
  options,
  onChange,
  stacked = false,
}: SelectProps<T>) {
  return (
    <label className={`text-sm text-quiet ${stacked ? "block" : "flex items-center gap-2"}`}>
      {label}
      <select
        value={value}
        onChange={(event) => onChange(event.target.value as T)}
        className={`min-h-11 min-w-0 rounded-md border border-line bg-page px-3 text-[15px] text-ink ${stacked ? "mt-1 w-full" : ""}`}
      >
        {(Object.entries(options) as [T, string][]).map(([key, text]) => (
          <option key={key} value={key}>
            {text}
          </option>
        ))}
      </select>
    </label>
  );
}
