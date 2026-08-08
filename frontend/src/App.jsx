import { useState } from 'react'
import { useGeneration } from './useGeneration'
import { PRESETS } from './presets'
import './App.css'

const MODES = [
  { id: 'preset', label: 'Presets' },
  { id: 'custom', label: 'Freeform' },
  { id: 'builder', label: 'Composer' },
]

const GENRE_OPTIONS = [
  'battle orchestral',
  '8-bit chiptune',
  'synthwave space',
  'acoustic folk',
  'dark ambient',
  'high-speed techno',
  'mysterious puzzle',
  'uplifting victory',
  'boss fight metal',
  'relaxed exploration',
]

function App() {
  const [mode, setMode] = useState('preset')
  const [preset, setPreset] = useState(PRESETS[0].id)
  const [prompt, setPrompt] = useState('')
  const [genre, setGenre] = useState(GENRE_OPTIONS[0])
  const [instruments, setInstruments] = useState('')
  const [mood, setMood] = useState('')
  const { state, audioUrl, errorMessage, generate } = useGeneration()
  const isBusy = state === 'generating'

  function buildRequest() {
    if (mode === 'custom' && prompt.trim()) {
      return { prompt: prompt.trim() }
    }
    if (mode === 'builder' && genre.trim()) {
      const list = instruments
        .split(',')
        .map((item) => item.trim())
        .filter(Boolean)
        .slice(0, 8)
      return {
        genre: genre.trim(),
        instruments: list,
        mood: mood.trim() || undefined,
      }
    }
    return { preset }
  }

  const canGenerate =
    mode === 'preset' ||
    (mode === 'custom' && prompt.trim() !== '') ||
    (mode === 'builder' && genre.trim() !== '')

  return (
    <main className="app">
      <header className="topbar">
        <span className="hud-tag">&#9670; LYRIA-3 &#183; GAME AUDIO SYNTHESIZER</span>
        <h1 className="hud-title">
          GAME MUSIC <em>GENERATOR</em>
        </h1>
        <p className="hud-sub">
          Compose 30-second instrumental loops for any scene. Pick a preset, describe
          a vibe, or engineer a track stitch by stitch.
        </p>
      </header>

      <section className="deck">
        <div className="mode-switch" role="tablist" aria-label="Input mode">
          {MODES.map((item) => (
            <button
              key={item.id}
              type="button"
              role="tab"
              aria-selected={mode === item.id}
              className={mode === item.id ? 'active' : ''}
              onClick={() => setMode(item.id)}
              disabled={isBusy}
            >
              {item.label}
            </button>
          ))}
        </div>

        <div className="panel" role="tabpanel">
          {mode === 'preset' && (
            <div className="field">
              <label htmlFor="preset">PICK A THEME</label>
              <select
                id="preset"
                value={preset}
                onChange={(event) => setPreset(event.target.value)}
              >
                {PRESETS.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.label}
                  </option>
                ))}
              </select>
            </div>
          )}

          {mode === 'custom' && (
            <div className="field">
              <label htmlFor="prompt">DESCRIBE YOUR SCENE</label>
              <input
                id="prompt"
                type="text"
                value={prompt}
                onChange={(event) => setPrompt(event.target.value)}
                placeholder="e.g. a calm bossa nova drifting through a beach resort lobby"
                maxLength={1000}
              />
              <span className="hint">Lyria composes directly from your words.</span>
            </div>
          )}

          {mode === 'builder' && (
            <div className="builder-fields">
              <div className="field">
                <label htmlFor="genre">GENRE</label>
                <select
                  id="genre"
                  value={genre}
                  onChange={(event) => setGenre(event.target.value)}
                >
                  {GENRE_OPTIONS.map((item) => (
                    <option key={item} value={item}>
                      {item}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label htmlFor="instruments">INSTRUMENTS</label>
                <input
                  id="instruments"
                  type="text"
                  value={instruments}
                  onChange={(event) => setInstruments(event.target.value)}
                  placeholder="piano, strings, taiko drums (comma separated)"
                  maxLength={320}
                />
              </div>
              <div className="field">
                <label htmlFor="mood">MOOD</label>
                <input
                  id="mood"
                  type="text"
                  value={mood}
                  onChange={(event) => setMood(event.target.value)}
                  placeholder="optional — e.g. tense, triumphant, cozy"
                  maxLength={200}
                />
              </div>
            </div>
          )}
        </div>

        <button
          type="button"
          className="generate-btn"
          onClick={() => generate(buildRequest())}
          disabled={!canGenerate}
        >
          {isBusy ? (
            <span className="composing">
              <span className="spinner" aria-hidden="true" />
              COMPOSING TRACK&#8230;
            </span>
          ) : (
            <span>&#9654; COMPOSE TRACK</span>
          )}
        </button>

        {state === 'generating' && (
          <p className="status gen">SYNTHESIZING &#8230; ETA ~30 SECONDS</p>
        )}
        {state === 'error' && errorMessage && (
          <p className="status err">[!] {errorMessage}</p>
        )}
        {state === 'done' && (
          <section className="player">
            <div className="player-head">
              <span className="eq" aria-hidden="true">
                <i></i>
                <i></i>
                <i></i>
                <i></i>
                <i></i>
              </span>
              <span className="player-title">TRACK LOCKED &#183; LOOP 30S</span>
            </div>
            <audio src={audioUrl} controls loop />
            <a className="download" href={audioUrl} download>
              &#9660; DOWNLOAD TRACK
            </a>
          </section>
        )}
      </section>
    </main>
  )
}

export default App