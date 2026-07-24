import { useState, useRef, useEffect } from 'react'

interface SearchResult {
  id: number
  name: string
  plugin_name: string
  manufacturer: string
  instrument_type: string | null
  score: number
  has_preview: boolean
}

interface ResultCardProps {
  result: SearchResult
  apiUrl: string
  isPlaying: boolean
  onPlay: (id: number) => void
  onStop: () => void
  onLoad: (id: number) => Promise<{ status: string; message: string }>
}

export function ResultCard({ result, apiUrl, isPlaying, onPlay, onStop, onLoad }: ResultCardProps) {
  const [loading, setLoading] = useState(false)
  const [loadMessage, setLoadMessage] = useState<string | null>(null)
  const audioRef = useRef<HTMLAudioElement | null>(null)

  useEffect(() => {
    if (!isPlaying && audioRef.current) {
      audioRef.current.pause()
      audioRef.current.currentTime = 0
    }
  }, [isPlaying])

  const togglePlay = () => {
    if (isPlaying) {
      onStop()
    } else {
      onPlay(result.id)
      if (audioRef.current) {
        audioRef.current.play()
      }
    }
  }

  const handleLoad = async () => {
    setLoading(true)
    setLoadMessage(null)
    try {
      const res = await onLoad(result.id)
      setLoadMessage(res.status === 'success' ? 'Loaded!' : res.message)
    } catch {
      setLoadMessage('Connection error')
    } finally {
      setLoading(false)
      setTimeout(() => setLoadMessage(null), 3000)
    }
  }

  const scorePercent = Math.round(result.score * 100)

  return (
    <div className="border border-yellow-500/20 bg-yellow-500/[0.02] hover:border-yellow-500/40 transition-colors">
      {/* Audio element (hidden) */}
      {result.has_preview && (
        <audio
          ref={audioRef}
          src={`${apiUrl}/preview/${result.id}`}
          onEnded={onStop}
          preload="none"
        />
      )}

      <div className="p-4">
        {/* Header: name + score */}
        <div className="flex items-start justify-between gap-2 mb-2">
          <h3 className="text-sm font-medium text-yellow-500 leading-tight">{result.name}</h3>
          <span className="text-xs text-yellow-500/40 shrink-0">{scorePercent}%</span>
        </div>

        {/* Plugin + type */}
        <div className="flex items-center gap-2 mb-4">
          <span className="text-xs text-yellow-500/50">{result.plugin_name}</span>
          {result.instrument_type && (
            <>
              <span className="text-yellow-500/20">|</span>
              <span className="text-xs text-yellow-500/40 uppercase tracking-wider">
                {result.instrument_type}
              </span>
            </>
          )}
        </div>

        {/* Actions */}
        <div className="flex items-center gap-2">
          {/* Play button */}
          {result.has_preview && (
            <button
              onClick={togglePlay}
              className={`flex items-center gap-2 px-3 py-1.5 border text-xs uppercase tracking-wider transition-colors
                ${isPlaying
                  ? 'border-yellow-500 bg-yellow-500/20 text-yellow-500'
                  : 'border-yellow-500/30 text-yellow-500/60 hover:border-yellow-500/60 hover:text-yellow-500'
                }`}
            >
              {isPlaying ? (
                <>
                  <svg className="w-3 h-3" fill="currentColor" viewBox="0 0 24 24">
                    <rect x="6" y="4" width="4" height="16" />
                    <rect x="14" y="4" width="4" height="16" />
                  </svg>
                  Stop
                </>
              ) : (
                <>
                  <svg className="w-3 h-3" fill="currentColor" viewBox="0 0 24 24">
                    <path d="M8 5v14l11-7z" />
                  </svg>
                  Preview
                </>
              )}
            </button>
          )}

          {/* Load button */}
          <button
            onClick={handleLoad}
            disabled={loading}
            className="flex items-center gap-2 px-3 py-1.5 border border-yellow-500/30 text-xs uppercase tracking-wider
              text-yellow-500/60 hover:border-yellow-500 hover:text-yellow-500 hover:bg-yellow-500/10
              disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          >
            {loading ? (
              <>
                <div className="w-3 h-3 border border-yellow-500/30 border-t-yellow-500 rounded-full animate-spin" />
                Loading...
              </>
            ) : (
              <>
                <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                    d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                </svg>
                Load
              </>
            )}
          </button>

          {/* Status message */}
          {loadMessage && (
            <span className={`text-xs ${loadMessage === 'Loaded!' ? 'text-green-500' : 'text-red-400'}`}>
              {loadMessage}
            </span>
          )}
        </div>
      </div>
    </div>
  )
}
