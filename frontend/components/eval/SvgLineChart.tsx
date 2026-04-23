import React from "react";

type Props = {
  values: number[];
  height?: number;
  stroke?: string;
};

export default function SvgLineChart({ values, height = 120, stroke = "#22c55e" }: Props) {
  if (values.length === 0) {
    return <div className="text-sm text-slate-400">No data available.</div>;
  }

  const width = 360;
  const min = Math.min(...values, 0.45);
  const max = Math.max(...values, 0.75);
  const span = Math.max(0.01, max - min);
  const points = values
    .map((value, index) => {
      const x = values.length === 1 ? width / 2 : (index / (values.length - 1)) * width;
      const y = height - ((value - min) / span) * height;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
  const fiftyY = height - ((0.5 - min) / span) * height;

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="h-28 w-full overflow-visible">
      <line x1="0" x2={width} y1={fiftyY} y2={fiftyY} stroke="rgba(255,255,255,.25)" strokeDasharray="5 5" />
      <polyline points={points} fill="none" stroke={stroke} strokeWidth="5" strokeLinecap="round" strokeLinejoin="round" />
      {values.map((value, index) => {
        const x = values.length === 1 ? width / 2 : (index / (values.length - 1)) * width;
        const y = height - ((value - min) / span) * height;
        return <circle key={`${value}-${index}`} cx={x} cy={y} r="5" fill="#f8fafc" stroke={stroke} strokeWidth="3" />;
      })}
    </svg>
  );
}
