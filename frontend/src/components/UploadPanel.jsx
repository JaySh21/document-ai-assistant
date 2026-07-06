import { AlertCircle, CheckCircle2, FileUp, Loader2, UploadCloud } from "lucide-react";
import { useCallback, useRef, useState } from "react";

import { getErrorMessage, uploadDocument } from "../api/client";

const ALLOWED_TYPES = [".pdf", ".txt"];
const MAX_SIZE_MB = 20;

/**
 * Left-hand panel: drag & drop / click-to-browse document upload, with a
 * progress bar during upload and a summary card once indexing succeeds.
 */
export default function UploadPanel({ onUploadSuccess, documentInfo }) {
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState(null);
  const inputRef = useRef(null);

  const validateFile = (file) => {
    const ext = "." + file.name.split(".").pop().toLowerCase();
    if (!ALLOWED_TYPES.includes(ext)) {
      return `Unsupported file type "${ext}". Please upload a PDF or TXT file.`;
    }
    if (file.size === 0) {
      return "This file is empty.";
    }
    if (file.size / (1024 * 1024) > MAX_SIZE_MB) {
      return `File is too large. Maximum size is ${MAX_SIZE_MB} MB.`;
    }
    return null;
  };

  const handleFile = useCallback(async (file) => {
    setError(null);
    const validationError = validateFile(file);
    if (validationError) {
      setError(validationError);
      return;
    }

    setIsUploading(true);
    setProgress(0);
    try {
      const result = await uploadDocument(file, setProgress);
      onUploadSuccess({
        filename: result.filename,
        pages: result.pages,
        chunks: result.chunks,
      });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setIsUploading(false);
    }
  }, [onUploadSuccess]);

  const onDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) handleFile(file);
  };

  const onBrowseSelect = (e) => {
    const file = e.target.files?.[0];
    if (file) handleFile(file);
    e.target.value = ""; // allow re-selecting the same file later
  };

  return (
    <div className="flex flex-col gap-4">
      <div>
        <h2 className="font-semibold text-gray-900 dark:text-white mb-1">Document</h2>
        <p className="text-sm text-gray-500 dark:text-gray-400">
          Upload a PDF or TXT file to start asking questions.
        </p>
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={onDrop}
        onClick={() => inputRef.current?.click()}
        role="button"
        tabIndex={0}
        className={`cursor-pointer rounded-2xl border-2 border-dashed p-8 flex flex-col items-center justify-center text-center transition-colors
          ${isDragging
            ? "border-brand-500 bg-brand-50 dark:bg-brand-900/20"
            : "border-gray-300 dark:border-gray-700 hover:border-brand-400 dark:hover:border-brand-500"
          }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.txt"
          className="hidden"
          onChange={onBrowseSelect}
        />
        {isUploading ? (
          <Loader2 className="animate-spin text-brand-600 mb-3" size={32} />
        ) : (
          <UploadCloud className="text-brand-500 mb-3" size={32} />
        )}
        <p className="text-sm font-medium text-gray-700 dark:text-gray-200">
          {isUploading ? "Uploading & indexing..." : "Drag & drop your file here"}
        </p>
        <p className="text-xs text-gray-400 mt-1">or click to browse — PDF or TXT, up to {MAX_SIZE_MB}MB</p>
      </div>

      {isUploading && (
        <div className="w-full bg-gray-200 dark:bg-gray-800 rounded-full h-2 overflow-hidden">
          <div
            className="bg-brand-600 h-2 rounded-full transition-all duration-200"
            style={{ width: `${progress}%` }}
          />
        </div>
      )}

      {error && (
        <div className="flex items-start gap-2 text-sm text-red-700 dark:text-red-400 bg-red-50 dark:bg-red-900/20 rounded-xl p-3">
          <AlertCircle size={16} className="mt-0.5 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {documentInfo && !isUploading && (
        <div className="flex items-start gap-2 text-sm text-green-700 dark:text-green-400 bg-green-50 dark:bg-green-900/20 rounded-xl p-3">
          <CheckCircle2 size={16} className="mt-0.5 flex-shrink-0" />
          <div>
            <p className="font-medium flex items-center gap-1.5">
              <FileUp size={14} /> {documentInfo.filename}
            </p>
            <p className="text-xs mt-0.5 text-green-600 dark:text-green-500">
              {documentInfo.pages} page{documentInfo.pages !== 1 ? "s" : ""} · {documentInfo.chunks} chunks indexed
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
