const SIZE = 220;
const MIDDLE = SIZE / 2;
const RADIUS = 86;
const DIRECTIONS = [
  ["N", 0],
  ["E", 90],
  ["S", 180],
  ["W", 270],
] as const;

function point(bearing: number, radius: number): string {
  const angle = (bearing * Math.PI) / 180;
  const x = MIDDLE + radius * Math.sin(angle);
  const y = MIDDLE - radius * Math.cos(angle);
  return `${x.toFixed(1)},${y.toFixed(1)}`;
}

/** How high the neighbours stand above the roof in each direction, seen from above. */
export function Skyline({ degrees }: { degrees: readonly number[] }) {
  const step = 360 / degrees.length;
  const highest = degrees.indexOf(Math.max(...degrees));
  return (
    <figure className="mx-auto max-w-60">
      <svg viewBox={`0 0 ${SIZE} ${SIZE}`} aria-hidden="true" className="w-full">
        {[30, 60, 90].map((angle) => (
          <circle
            key={angle}
            cx={MIDDLE}
            cy={MIDDLE}
            r={(angle / 90) * RADIUS}
            className="fill-none stroke-line"
          />
        ))}
        {degrees.map((angle, index) => {
          if (angle <= 0) return null;
          const [from, to] = [index * step, (index + 1) * step];
          const radius = (angle / 90) * RADIUS;
          return (
            <path
              key={from}
              d={`M${MIDDLE},${MIDDLE}L${point(from, radius)}A${radius},${radius} 0 0 1 ${point(to, radius)}Z`}
              className="fill-accent"
            />
          );
        })}
        {DIRECTIONS.map(([name, bearing]) => {
          const [x, y] = point(bearing, RADIUS + 13).split(",");
          return (
            <text
              key={name}
              x={x}
              y={y}
              textAnchor="middle"
              dominantBaseline="central"
              className="fill-quiet text-[13px]"
            >
              {name}
            </text>
          );
        })}
      </svg>
      <figcaption className="mt-2 text-sm text-quiet">
        Height of the skyline seen from the roof. The rings are 30°, 60° and 90°. The highest point
        is {degrees[highest]}° at a bearing of {highest * step}° to {(highest + 1) * step}°, counted
        from north over east.
      </figcaption>
    </figure>
  );
}
