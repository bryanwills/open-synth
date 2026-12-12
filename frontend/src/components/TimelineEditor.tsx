import React, { useState } from 'react';

interface Segment {
  id: string;
  avatar: string;
  voice: string;
  script: string;
}

interface TimelineEditorProps {
  initialSegments: Segment[];
  avatars: Array<{ id: string; name: string }>;
  voices: Array<{ id: string; name: string }>;
  onSave: (segments: Segment[]) => void;
  onCancel: () => void;
}

const TimelineEditor: React.FC<TimelineEditorProps> = ({
  initialSegments,
  avatars,
  voices,
  onSave,
  onCancel,
}) => {
  const [segments, setSegments] = useState<Segment[]>(initialSegments);
  const [editingIndex, setEditingIndex] = useState<number | null>(null);

  const addSegment = () => {
    const newSegment: Segment = {
      id: `segment-${Date.now()}`,
      avatar: avatars.length > 0 ? avatars[0].id : 'business_woman',
      voice: voices.length > 0 ? voices[0].id : 'en-US-JennyNeural',
      script: '',
    };
    setSegments([...segments, newSegment]);
  };

  const deleteSegment = (index: number) => {
    setSegments(segments.filter((_, i) => i !== index));
    if (editingIndex === index) setEditingIndex(null);
  };

  const duplicateSegment = (index: number) => {
    const copy = { ...segments[index], id: `segment-${Date.now()}` };
    setSegments([...segments.slice(0, index + 1), copy, ...segments.slice(index + 1)]);
  };

  const moveSegment = (index: number, direction: 'up' | 'down') => {
    const newSegments = [...segments];
    if (direction === 'up' && index > 0) {
      [newSegments[index - 1], newSegments[index]] = [newSegments[index], newSegments[index - 1]];
    } else if (direction === 'down' && index < newSegments.length - 1) {
      [newSegments[index + 1], newSegments[index]] = [newSegments[index], newSegments[index + 1]];
    }
    setSegments(newSegments);
  };

  const updateSegment = (index: number, field: string, value: string) => {
    setSegments(segments.map((seg, i) =>
      i === index ? { ...seg, [field]: value } : seg
    ));
  };

  const handleSave = () => {
    onSave(segments);
  };

  const findAvatarName = (avatarId: string) => avatars.find(a => a.id === avatarId)?.name || avatarId;
  const findVoiceName = (voiceId: string) => voices.find(v => v.id === voiceId)?.name || voiceId;

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <h2 className="text-2xl font-bold mb-4">Manage Video Segments</h2>
      <p className="text-sm text-gray-600 mb-6">
        Each segment generates a separate video clip. All clips are concatenated with transitions.
      </p>

      <div className="space-y-3">
        {segments.map((seg, index) => (
          <div key={seg.id} className={`border rounded-lg p-4 ${editingIndex === index ? 'bg-orange-50' : ''}`}>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <span className="text-lg">{index + 1}</span>
                <span className="text-gray-500 text-sm">{findAvatarName(seg.avatar)} • {findVoiceName(seg.voice)}</span>
              </div>

              <div className="flex gap-2">
                <button
                  onClick={() => setEditingIndex(index)}
                  className="px-3 py-1 bg-yellow-100 hover:bg-yellow-200 rounded text-sm font-medium"
                  title="Edit"
                >
                  ✏️
                </button>
                <button
                  onClick={() => duplicateSegment(index)}
                  className="px-3 py-1 bg-blue-100 hover:bg-blue-200 rounded text-sm font-medium"
                  title="Duplicate"
                >
                  📑
                </button>
                <button
                  onClick={() => moveSegment(index, 'up')}
                  className="px-3 py-1 bg-gray-100 hover:bg-gray-200 rounded text-sm font-medium"
                  title="Move Up"
                >
                  ↑
                </button>
                <button
                  onClick={() => moveSegment(index, 'down')}
                  className="px-3 py-1 bg-gray-100 hover:bg-gray-200 rounded text-sm font-medium"
                  title="Move Down"
                >
                  ↓
                </button>
                <button
                  onClick={() => deleteSegment(index)}
                  className="px-3 py-1 bg-red-100 hover:bg-red-200 rounded text-sm font-medium"
                  title="Delete"
                >
                  ✕
                </button>
              </div>
            </div>

            <div className="mt-2 text-sm text-gray-800 break-words">
              <p>{seg.script}</p>
            </div>

            {editingIndex === index && (
              <div className="mt-3 space-y-3 pt-3 border-t">
                <div>
                  <label className="block text-sm font-medium">Avatar</label>
                  <select
                    value={seg.avatar}
                    onChange={(e) => updateSegment(index, 'avatar', e.target.value)}
                    className="border rounded-md px-3 py-2 w-full text-sm"
                  >
                    {avatars.map(a => (
                      <option key={a.id} value={a.id}>{a.name}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium">Voice</label>
                  <select
                    value={seg.voice}
                    onChange={(e) => updateSegment(index, 'voice', e.target.value)}
                    className="border rounded-md px-3 py-2 w-full text-sm"
                  >
                    {voices.map(v => (
                      <option key={v.id} value={v.id}>{v.name} ({v.id})</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium">Script</label>
                  <textarea
                    value={seg.script}
                    onChange={(e) => updateSegment(index, 'script', e.target.value)}
                    rows={4}
                    className="border rounded-md px-3 py-2 w-full text-sm"
                    placeholder="Enter segment script..."
                  />
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => setEditingIndex(null)}
                    className="px-3 py-2 bg-yellow-100 hover:bg-yellow-200 rounded text-sm font-medium"
                  >
                    Done
                  </button>
                </div>
              </div>
            )}
          </div>
        ))}
      </div>

      <div className="mt-6 flex gap-4">
        <button onClick={addSegment}
          className="px-4 py-2 bg-blue-500 hover:bg-blue-600 text-white font-medium rounded"
        >
          + Add Segment
        </button>
        <button onClick={handleSave}
          className="px-4 py-2 bg-purple-500 hover:bg-purple-600 text-white font-medium rounded"
        >
          ✅ Save & Generate
        </button>
        <button onClick={onCancel}
          className="px-4 py-2 bg-gray-200 hover:bg-gray-300 text-gray-800 font-medium rounded"
        >
          Cancel
        </button>
      </div>
    </div>
  );
};

export default TimelineEditor;