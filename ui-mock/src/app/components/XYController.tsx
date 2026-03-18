import { useState, useRef, useEffect } from 'react';

interface XYControllerProps {
  xLabel: string;
  yLabel: string;
  onPositionChange?: (x: number, y: number) => void;
}

export function XYController({ xLabel, yLabel, onPositionChange }: XYControllerProps) {
  const [position, setPosition] = useState({ x: 50, y: 50 });
  const [isDragging, setIsDragging] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  const handleMouseDown = () => {
    setIsDragging(true);
  };

  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      if (!isDragging || !containerRef.current) return;

      const rect = containerRef.current.getBoundingClientRect();
      const x = Math.max(0, Math.min(100, ((e.clientX - rect.left) / rect.width) * 100));
      const y = Math.max(0, Math.min(100, ((e.clientY - rect.top) / rect.height) * 100));

      setPosition({ x, y });
      onPositionChange?.(x, 100 - y);
    };

    const handleMouseUp = () => {
      setIsDragging(false);
    };

    if (isDragging) {
      document.addEventListener('mousemove', handleMouseMove);
      document.addEventListener('mouseup', handleMouseUp);
    }

    return () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
    };
  }, [isDragging, onPositionChange]);

  return (
    <div className="flex flex-col gap-4">
      <div className="relative">
        <div
          ref={containerRef}
          className="relative w-full aspect-square border-2 border-yellow-500/40 bg-black cursor-crosshair"
          onMouseDown={handleMouseDown}
        >
          {/* Grid lines */}
          <div className="absolute inset-0 grid grid-cols-4 grid-rows-4">
            {Array.from({ length: 16 }).map((_, i) => (
              <div key={i} className="border border-yellow-500/10" />
            ))}
          </div>

          {/* Cursor */}
          <div
            className="absolute w-4 h-4 -ml-2 -mt-2 border-2 border-yellow-500 bg-yellow-500/20 rounded-full transition-shadow cursor-grab active:cursor-grabbing"
            style={{
              left: `${position.x}%`,
              top: `${position.y}%`,
              boxShadow: '0 0 20px rgba(234, 179, 8, 0.5)',
            }}
          />

          {/* Crosshair lines */}
          <div
            className="absolute w-full h-px bg-yellow-500/20"
            style={{ top: `${position.y}%` }}
          />
          <div
            className="absolute h-full w-px bg-yellow-500/20"
            style={{ left: `${position.x}%` }}
          />
        </div>

        {/* Y-axis label */}
        <div className="absolute -left-24 top-0 bottom-0 flex items-center justify-center">
          <span className="text-yellow-500 text-xs uppercase tracking-wider transform -rotate-90 whitespace-nowrap">
            {yLabel}
          </span>
        </div>

        {/* X-axis label */}
        <div className="mt-2 flex justify-center">
          <span className="text-yellow-500 text-xs uppercase tracking-wider">
            {xLabel}
          </span>
        </div>
      </div>
    </div>
  );
}