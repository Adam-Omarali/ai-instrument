export function Waveform() {
  // Generate random waveform data
  const bars = 80;
  const heights = Array.from({ length: bars }, () => Math.random() * 100);

  return (
    <div className="w-full h-full flex items-center justify-center gap-[2px] px-4">
      {heights.map((height, i) => (
        <div
          key={i}
          className="flex-1 bg-yellow-500/60"
          style={{ height: `${height}%` }}
        />
      ))}
    </div>
  );
}