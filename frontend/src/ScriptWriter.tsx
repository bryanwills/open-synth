import { useState } from 'react';

interface ScriptWriterProps {
  onScriptGenerated: (script: string) => void;
}

const TONES = [
  { id: 'professional', label: 'Professional', description: 'Clear, confident, authoritative' },
  { id: 'casual', label: 'Casual', description: 'Friendly, conversational, relaxed' },
  { id: 'enthusiastic', label: 'Enthusiastic', description: 'Energetic, upbeat, inspiring' },
  { id: 'warm', label: 'Warm', description: 'Approachable, sincere, personable' },
];

const LENGTHS = [
  { id: 'short', label: 'Short', description: '60-90 seconds' },
  { id: 'medium', label: 'Medium', description: '2-3 minutes' },
  { id: 'long', label: 'Long', description: '4-6 minutes' },
];

export default function ScriptWriter({ onScriptGenerated }: ScriptWriterProps) {
  const [topic, setTopic] = useState('');
  const [tone, setTone] = useState('professional');
  const [length, setLength] = useState('medium');
  const [generating, setGenerating] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [mode, setMode] = useState<'generate' | 'improve'>('generate');

  const handleGenerate = async () => {
    if (!topic.trim()) {
      setError('Please enter a topic');
      return;
    }

    setGenerating(true);
    setError(null);
    setResult(null);

    try {
      const response = await fetch('/api/scripts/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          topic: topic.trim(),
          tone,
          length,
        }),
      });

      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || `HTTP ${response.status}`);
      }

      const data = await response.json();
      setResult(data.script);
    } catch (err: any) {
      setError(err.message || 'Failed to generate script');
    } finally {
      setGenerating(false);
    }
  };

  const handleImprove = async () => {
    if (!result) {
      setError('Generate a script first');
      return;
    }

    setGenerating(true);
    setError(null);

    try {
      const response = await fetch('/api/scripts/improve', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          script: result,
        }),
      });

      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || `HTTP ${response.status}`);
      }

      const data = await response.json();
      setResult(data.script);
    } catch (err: any) {
      setError(err.message || 'Failed to improve script');
    } finally {
      setGenerating(false);
    }
  };

  const handleUse = () => {
    if (result) {
      onScriptGenerated(result);
    }
  };

  return (
    <div className="script-writer">
      <div className="script-writer-header">
        <h3>AI Script Writer</h3>
        <div className="script-writer-modes">
          <button
            className={`btn mode-btn ${mode === 'generate' ? 'active' : ''}`}
            onClick={() => setMode('generate')}
          >
            Generate
          </button>
          <button
            className={`btn mode-btn ${mode === 'improve' ? 'active' : ''}`}
            onClick={() => setMode('improve')}
            disabled={!result}
          >
            Improve
          </button>
        </div>
      </div>

      <div className="script-writer-controls">
        {mode === 'generate' ? (
          <>
            <div className="script-field">
              <label className="form-label">Topic</label>
              <input
                type="text"
                className="form-input"
                placeholder="e.g., Company onboarding process"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
              />
            </div>

            <div className="script-field">
              <label className="form-label">Tone</label>
              <div className="tone-options">
                {TONES.map((t) => (
                  <button
                    key={t.id}
                    className={`options-btn ${tone === t.id ? 'active' : ''}`}
                    onClick={() => setTone(t.id)}
                    title={t.description}
                  >
                    {t.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="script-field">
              <label className="form-label">Length</label>
              <div className="tone-options">
                {LENGTHS.map((l) => (
                  <button
                    key={l.id}
                    className={`options-btn ${length === l.id ? 'active' : ''}`}
                    onClick={() => setLength(l.id)}
                    title={l.description}
                  >
                    {l.label}
                  </button>
                ))}
              </div>
            </div>

            <button
              className="btn primary generate-btn"
              onClick={handleGenerate}
              disabled={generating}
            >
              {generating ? 'Generating…' : 'Generate Script'}
            </button>
          </>
        ) : (
          <button
            className="btn primary generate-btn"
            onClick={handleImprove}
            disabled={generating}
          >
            {generating ? 'Improving…' : 'Improve Script'}
          </button>
        )}
      </div>

      {error && <p className="script-error">{error}</p>}

      {result && (
        <div className="script-result">
          <h4>Generated Script</h4>
          <textarea
            className="form-input"
            rows={10}
            value={result}
            readOnly
          />
          <div className="script-result-actions">
            <button
              className="btn"
              onClick={() => {
                navigator.clipboard.writeText(result);
              }}
            >
              Copy
            </button>
            <button className="btn primary" onClick={handleUse}>
              Use Script
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
