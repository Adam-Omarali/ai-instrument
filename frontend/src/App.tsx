import { useState } from 'react'
import './App.css'
import { SearchBar } from './components/SearchBar'
import { ResultCard } from './components/ResultCard'

const API_URL = 'http://localhost:8000'

interface SearchResult {
  id: number
  name: string
  plugin_name: string
  manufacturer: string
  instrument_type: string | null
  score: number
  has_preview: boolean
}

function App() {
  const [results, setResults] = useState<SearchResult[]>([])
  const [searching, setSearching] = useState(false)
  const [query, setQuery] = useState('')
  const [playingId, setPlayingId] = useState<number | null>(null)

  const handleSearch = async (q: string) => {
    setQuery(q)
    setSearching(true)
    try {
      const res = await fetch(`${API_URL}/search?q=${encodeURIComponent(q)}&top_k=12`)
      const data = await res.json()
      setResults(data.results)
    } catch {
      setResults([])
    } finally {
      setSearching(false)
    }
  }

  const handleLoad = async (id: number) => {
    const res = await fetch(`${API_URL}/load/${id}`, { method: 'POST' })
    return res.json()
  }

  return (
    <div className="min-h-screen w-screen bg-black text-yellow-500">
      <div className="w-full px-8 py-8">
        <h1 className="text-2xl uppercase tracking-[0.3em] mb-8 font-light">Sonic</h1>

        <SearchBar onSearch={handleSearch} />

        {searching && (
          <div className="flex items-center justify-center py-20">
            <div className="w-8 h-8 border-2 border-yellow-500/30 border-t-yellow-500 rounded-full animate-spin" />
            <span className="ml-4 text-sm text-yellow-500/60 uppercase tracking-wider">Searching...</span>
          </div>
        )}

        {!searching && results.length > 0 && (
          <div className="mt-8">
            <p className="text-xs text-yellow-500/50 uppercase tracking-wider mb-4">
              {results.length} results for "{query}"
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {results.map((r) => (
                <ResultCard
                  key={r.id}
                  result={r}
                  apiUrl={API_URL}
                  isPlaying={playingId === r.id}
                  onPlay={(id) => setPlayingId(id)}
                  onStop={() => setPlayingId(null)}
                  onLoad={handleLoad}
                />
              ))}
            </div>
          </div>
        )}

        {!searching && query && results.length === 0 && (
          <div className="flex items-center justify-center py-20">
            <p className="text-sm text-yellow-500/40">No results found</p>
          </div>
        )}
      </div>
    </div>
  )
}

export default App
