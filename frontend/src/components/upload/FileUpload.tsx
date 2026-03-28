import { useCallback, useRef, useState } from 'react';
import { Upload, FileUp } from 'lucide-react';
import { uploadFiles } from '../../lib/api';
import { useUploadProgress } from '../../hooks/useUploadProgress';

export default function FileUpload() {
  const [dragging, setDragging] = useState(false);
  const [appleFile, setAppleFile] = useState<File | null>(null);
  const [fitbodFile, setFitbodFile] = useState<File | null>(null);
  const appleRef = useRef<HTMLInputElement>(null);
  const fitbodRef = useRef<HTMLInputElement>(null);

  const { progress, setUploading, startTracking } = useUploadProgress();
  const busy = progress.status === 'uploading' || progress.status === 'processing';

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    for (const file of Array.from(e.dataTransfer.files)) {
      if (file.name.endsWith('.zip')) setAppleFile(file);
      else if (file.name.endsWith('.csv')) setFitbodFile(file);
    }
  }, []);

  const handleSubmit = async () => {
    if (!appleFile && !fitbodFile) return;
    setUploading();

    try {
      const res = await uploadFiles(appleFile ?? undefined, fitbodFile ?? undefined);
      startTracking(res.dataset_id);
    } catch {
      // Error will be handled by the context/progress bar
    }
  };

  return (
    <div className="max-w-2xl mx-auto py-12 px-4">
      <h1 className="text-2xl font-bold mb-6" style={{ color: 'var(--text)' }}>
        Upload Health Data
      </h1>

      {/* Drop zone */}
      <div
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        className="rounded-xl border-2 border-dashed p-12 text-center transition-colors cursor-pointer"
        style={{
          borderColor: dragging ? 'var(--accent)' : 'var(--border)',
          background: dragging ? 'rgba(79,158,255,0.05)' : 'var(--card)',
        }}
        onClick={() => appleRef.current?.click()}
      >
        <Upload size={40} className="mx-auto mb-4" style={{ color: 'var(--accent)' }} />
        <p className="text-sm mb-1" style={{ color: 'var(--text)' }}>
          Drag & drop your Apple Health export (.zip) and/or Fitbod export (.csv)
        </p>
        <p className="text-xs" style={{ color: 'var(--sub)' }}>
          Or click to browse files
        </p>
      </div>

      {/* Hidden file inputs */}
      <input
        ref={appleRef}
        type="file"
        accept=".zip"
        className="hidden"
        onChange={(e) => e.target.files?.[0] && setAppleFile(e.target.files[0])}
      />
      <input
        ref={fitbodRef}
        type="file"
        accept=".csv"
        className="hidden"
        onChange={(e) => e.target.files?.[0] && setFitbodFile(e.target.files[0])}
      />

      {/* Selected files */}
      <div className="mt-6 space-y-3">
        <FileSlot
          label="Apple Health Export"
          accept=".zip"
          file={appleFile}
          onPick={() => appleRef.current?.click()}
          onClear={() => setAppleFile(null)}
        />
        <FileSlot
          label="Fitbod Export"
          accept=".csv"
          file={fitbodFile}
          onPick={() => fitbodRef.current?.click()}
          onClear={() => setFitbodFile(null)}
        />
      </div>

      {/* Upload button */}
      <button
        onClick={handleSubmit}
        disabled={(!appleFile && !fitbodFile) || busy}
        className="mt-6 w-full py-3 rounded-lg font-semibold text-sm transition-opacity disabled:opacity-40"
        style={{ background: 'var(--accent)', color: '#fff' }}
      >
        {busy ? 'Processing...' : 'Process Files'}
      </button>

      {/* Hint */}
      {busy && (
        <p className="mt-3 text-xs text-center" style={{ color: 'var(--sub)' }}>
          You can navigate to other pages — progress is tracked in the bar above.
        </p>
      )}
    </div>
  );
}

function FileSlot({
  label,
  accept,
  file,
  onPick,
  onClear,
}: {
  label: string;
  accept: string;
  file: File | null;
  onPick: () => void;
  onClear: () => void;
}) {
  return (
    <div
      className="flex items-center justify-between rounded-lg px-4 py-3 border"
      style={{ background: 'var(--panel)', borderColor: 'var(--border)' }}
    >
      <div className="flex items-center gap-3">
        <FileUp size={16} style={{ color: file ? 'var(--green)' : 'var(--sub)' }} />
        <div>
          <div className="text-sm font-medium" style={{ color: 'var(--text)' }}>
            {label}
          </div>
          <div className="text-xs" style={{ color: 'var(--sub)' }}>
            {file ? `${file.name} (${(file.size / 1024 / 1024).toFixed(1)} MB)` : `No file selected (${accept})`}
          </div>
        </div>
      </div>
      {file ? (
        <button onClick={onClear} className="text-xs px-2 py-1 rounded" style={{ color: 'var(--red)' }}>
          Remove
        </button>
      ) : (
        <button onClick={onPick} className="text-xs px-2 py-1 rounded" style={{ color: 'var(--accent)' }}>
          Browse
        </button>
      )}
    </div>
  );
}
