import { useDropzone } from 'react-dropzone';
import { useCallback } from 'react';

interface FileDropzoneProps {
  label: string;
  accept: Record<string, string[]>;
  file: File | null;
  onDrop: (file: File) => void;
  optional?: boolean;
}

export default function FileDropzone({
  label,
  accept,
  file,
  onDrop,
  optional = false,
}: FileDropzoneProps) {
  const handleDrop = useCallback(
    (accepted: File[]) => {
      if (accepted.length > 0) onDrop(accepted[0]);
    },
    [onDrop],
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop: handleDrop,
    accept,
    multiple: false,
  });

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <span className="text-sm font-medium text-[#E8EDF8]">{label}</span>
        {optional && (
          <span className="rounded bg-[#272B42] px-2 py-0.5 text-xs text-[#6B7594]">
            Optional
          </span>
        )}
      </div>
      <div
        {...getRootProps()}
        className={`flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed p-6 transition-colors ${
          isDragActive
            ? 'border-[#4F9EFF] bg-[#4F9EFF]/10'
            : file
              ? 'border-[#22D37A]/50 bg-[#22D37A]/5'
              : 'border-[#272B42] bg-[#12141F] hover:border-[#4F9EFF]/50'
        }`}
      >
        <input {...getInputProps()} />
        {file ? (
          <div className="flex items-center gap-2 text-sm text-[#22D37A]">
            <svg
              className="h-5 w-5"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M5 13l4 4L19 7"
              />
            </svg>
            <span>{file.name}</span>
            <span className="text-[#6B7594]">
              ({(file.size / 1024 / 1024).toFixed(1)} MB)
            </span>
          </div>
        ) : (
          <div className="flex flex-col items-center gap-1 text-center">
            <svg
              className="mb-1 h-8 w-8 text-[#6B7594]"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={1.5}
                d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
              />
            </svg>
            <span className="text-sm text-[#E8EDF8]">
              {isDragActive ? 'Drop file here' : 'Drop file here or click to browse'}
            </span>
            <span className="text-xs text-[#6B7594]">
              {Object.values(accept).flat().join(', ')}
            </span>
          </div>
        )}
      </div>
    </div>
  );
}
