import { Search } from 'lucide-react';
import { XYController } from './components/XYController';
import { InstrumentCard } from './components/InstrumentCard';

// Import VST images
import labsImage from 'figma:asset/f7e513fba1e0d24f1450253a8d938c366e8e45da.png';
import keyscapeImage from 'figma:asset/ff63e99265a150f01d5576440e1869b7d1298c03.png';
import cloudSupplyImage from 'figma:asset/c6de61d2b47ab5141fe4370088e42208c381ae17.png';
import aliciasKeysImage from 'figma:asset/ff454ddb3c7744086a34b88f42df9e5b3995bf5e.png';
import noireImage from 'figma:asset/fdead0870d33aa222efea8e5e6508b3983d65126.png';
import grandeurImage from 'figma:asset/29889a6d2517c3ad081d4ccc8c3452f7ed4ed198.png';

const mockResults = [
  { name: 'Crystal Shimmer', match: 94, image: keyscapeImage },
  { name: 'Midnight Velvet', match: 92, image: noireImage },
  { name: 'Ethereal Dreams', match: 89, image: grandeurImage },
  { name: 'Soft Whisper', match: 87, image: aliciasKeysImage },
  { name: 'piano_sample.wav', match: 85, isAudioFile: true },
  { name: 'Ambient Glow', match: 83, image: labsImage },
];

function App() {
  return (
    <div className="min-h-screen bg-black text-yellow-500" style={{ fontFamily: "'Roboto Mono', monospace" }}>
      <div className="max-w-7xl mx-auto px-6 py-8">
        {/* Header */}
        <div className="mb-12">
          <h1 className="text-2xl uppercase tracking-wider mb-8 text-yellow-500">Sonic</h1>
          
          {/* Search Bar */}
          <div className="relative">
            <div className="absolute left-4 top-1/2 -translate-y-1/2">
              <Search className="w-5 h-5 text-yellow-500/60" />
            </div>
            <input
              type="text"
              value="a piano that feels like fragile glass and is magical"
              readOnly
              className="w-full bg-black border-2 border-yellow-500/40 text-yellow-500 pl-12 pr-4 py-4 text-sm focus:outline-none focus:border-yellow-500 placeholder:text-yellow-500/40"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Left Column - XY Controller */}
          <div className="lg:col-span-1">
            {/* Identified Instrument Dropdown */}
            <div className="mb-4">
              <label className="block text-xs uppercase tracking-wider text-yellow-500 mb-2">
                Identified Instrument
              </label>
              <select className="w-full bg-black border-2 border-yellow-500/40 text-yellow-500 px-3 py-2 text-sm focus:outline-none focus:border-yellow-500">
                <option>Piano</option>
                <option>Guitar</option>
                <option>Synth</option>
                <option>Strings</option>
                <option>Bass</option>
                <option>Drums</option>
                <option>Brass</option>
                <option>Vocals</option>
              </select>
            </div>
            
            <div className="mb-4">
              <h2 className="text-sm uppercase tracking-wider text-yellow-500 mb-1">Audio Space</h2>
              <p className="text-xs text-yellow-500/60">Drag to refine search</p>
            </div>
            
            <div className="pl-24">
              <XYController
                xLabel="Bright → Dark"
                yLabel="Big → Small"
                onPositionChange={(x, y) => {
                  console.log('Position:', x, y);
                }}
              />
            </div>
          </div>

          {/* Right Column - Results */}
          <div className="lg:col-span-2">
            <div className="mb-6">
              <h2 className="text-sm uppercase tracking-wider text-yellow-500 mb-1">Search Results</h2>
              <p className="text-xs text-yellow-500/60">{mockResults.length} instruments found</p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {mockResults.map((result, index) => (
                <InstrumentCard
                  key={index}
                  name={result.name}
                  match={result.match}
                  image={result.image}
                  isAudioFile={result.isAudioFile}
                />
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;