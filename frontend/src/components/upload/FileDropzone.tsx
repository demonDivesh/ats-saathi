import { useRef, useState } from "react";
import { FileText, Loader2, Upload, X } from "lucide-react";

interface FileDropzoneProps {
  label: string;
  accept?: string;
  maxMb?: number;
  selectedFilename?: string | null;
  loading?: boolean;
  onFileSelected: (file: File) => void;
  onClear?: () => void;
}

export function FileDropzone({
  label,
  accept = ".pdf,.docx,.txt",
  maxMb = 5,
  selectedFilename,
  loading = false,
  onFileSelected,
  onClear,
}: FileDropzoneProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);

  const handleFiles = (files: FileList | null) => {
    if (!files || files.length === 0) return;
    onFileSelected(files[0]);
  };

  return (
    <div>
      <input
        ref={inputRef}
        type="file"
        accept={accept}
        className="hidden"
        onChange={(e) => {
          handleFiles(e.target.files);
          e.target.value = "";
        }}
      />
      <div
        role="button"
        tabIndex={0}
        onClick={() => inputRef.current?.click()}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            inputRef.current?.click();
          }
        }}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          handleFiles(e.dataTransfer.files);
        }}
        className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-4 py-5 text-center transition-colors ${
          dragging
            ? "border-brand bg-blue-50/60 dark:bg-blue-950/30"
            : "border-line bg-subtle/40 hover:border-brand/60 hover:bg-subtle/80"
        }`}
      >
        {loading ? (
          <div className="flex items-center gap-2 text-sm text-brand">
            <Loader2 className="h-4 w-4 animate-spin" />
            Extracting document text...
          </div>
        ) : selectedFilename ? (
          <div className="flex w-full items-center justify-between gap-2 text-left">
            <div className="flex items-center gap-2.5 min-w-0">
              <FileText className="h-5 w-5 shrink-0 text-brand" />
              <div className="min-w-0">
                <div className="truncate text-sm font-medium text-ink">{selectedFilename}</div>
                <div className="text-xs text-muted">Click or drop another file to replace</div>
              </div>
            </div>
            {onClear ? (
              <button
                type="button"
                aria-label="Remove uploaded file"
                onClick={(e) => {
                  e.stopPropagation();
                  onClear();
                }}
                className="rounded-md p-1 text-muted hover:bg-subtle hover:text-ink"
              >
                <X className="h-4 w-4" />
              </button>
            ) : null}
          </div>
        ) : (
          <>
            <Upload className="mb-2 h-5 w-5 text-brand" />
            <div className="text-sm font-medium text-ink">{label}</div>
            <div className="mt-0.5 text-xs text-muted">
              Drag and drop PDF, DOCX, or TXT (up to {maxMb} MB)
            </div>
          </>
        )}
      </div>
    </div>
  );
}
