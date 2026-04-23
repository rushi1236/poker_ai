import React from "react";

type BarDatum = {
  label: string;
  value: number;
  color?: string;
};

type Props = {
  data: BarDatum[];
  max?: number;
  valueFormatter?: (value: number) => string;
};

export default function SvgBarChart({ data, max, valueFormatter }: Props) {
  const ceiling = max ?? Math.max(1, ...data.map((item) => item.value));

  return (
    <div className="space-y-3">
      {data.map((item) => {
        const width = Math.max(2, Math.min(100, (item.value / ceiling) * 100));
        return (
          <div key={item.label}>
            <div className="mb-1 flex items-center justify-between text-xs text-slate-300">
              <span>{item.label}</span>
              <span>{valueFormatter ? valueFormatter(item.value) : item.value.toFixed(2)}</span>
            </div>
            <div className="h-3 overflow-hidden rounded-full bg-white/10">
              <div
                className="h-full rounded-full"
                style={{
                  width: `${width}%`,
                  background: item.color ?? "linear-gradient(90deg,#22c55e,#eab308)",
                }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}
