import { useState } from 'react';
import { Play, RefreshCw, Plus, Sparkles } from 'lucide-react';
import { Waveform } from './Waveform';

interface InstrumentCardProps {
  name: string;
  match: number;
  image?: string;
  isAudioFile?: boolean;
}

export function InstrumentCard({ name, match, image, isAudioFile }: InstrumentCardProps) {
  const [isHovered, setIsHovered] = useState(false);

  return (
    <div
      className="relative border-2 border-yellow-500/40 bg-black overflow-hidden group flex flex-col"
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      {/* Image or Audio Waveform */}
      <div className="aspect-video bg-black flex items-center justify-center relative overflow-hidden">
        {isAudioFile ? (
          <div className="w-full h-full flex items-center justify-center bg-black">
            <Waveform />
          </div>
        ) : image ? (
          <img
            src={image}
            alt={name}
            className="w-full h-full object-cover transition-transform group-hover:scale-105"
          />
        ) : (
          <div className="w-full h-full bg-yellow-500/5" />
        )}

        {/* Hover Overlay with Large Play Button */}
        {isHovered && (
          <div className="absolute inset-0 bg-black/80 flex items-center justify-center transition-opacity">
            <button className="w-20 h-20 rounded-full border-4 border-yellow-500 flex items-center justify-center hover:bg-yellow-500/20 transition-all hover:scale-110">
              <Play className="w-10 h-10 text-yellow-500 fill-yellow-500 ml-1" />
            </button>
          </div>
        )}
      </div>

      {/* Info */}
      <div className="p-4 border-t-2 border-yellow-500/40 flex-shrink-0">
        <div className="flex justify-between items-center gap-4 h-8">
          <h3 className="text-yellow-500 text-sm uppercase tracking-wide flex-1 line-clamp-1">
            {name}
          </h3>
          
          {/* Show action icons when hovered */}
          {isHovered && (
            <div className="flex items-center gap-3 shrink-0">
              <button className="w-8 h-8 border-2 border-yellow-500/60 flex items-center justify-center hover:bg-yellow-500/20 hover:border-yellow-500 transition-all">
                <RefreshCw className="w-4 h-4 text-yellow-500" />
              </button>
              <button className="w-8 h-8 border-2 border-yellow-500/60 flex items-center justify-center hover:bg-yellow-500/20 hover:border-yellow-500 transition-all">
                <Plus className="w-4 h-4 text-yellow-500" />
              </button>
              <button className="w-8 h-8 border-2 border-yellow-500/60 flex items-center justify-center hover:bg-yellow-500/20 hover:border-yellow-500 transition-all">
                <Sparkles className="w-4 h-4 text-yellow-500" />
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}