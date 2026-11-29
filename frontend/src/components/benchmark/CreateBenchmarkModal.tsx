import React, { useState } from 'react';
import { X, Sparkles, UploadCloud, AlertCircle, CheckCircle2 } from 'lucide-react';
import { apiUrl } from '../../services/api';

interface Props {
  suiteId?: string;
  isOpen: boolean;
  onClose: () => void;
  onSuccess: (datasetId: string) => void;
}

export const CreateBenchmarkModal: React.FC<Props> = ({
  suiteId,
  isOpen,
  onClose,
  onSuccess,
}) => {
  const [activeTab, setActiveTab] = useState<'synthetic' | 'upload'>('synthetic');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Synthetic generator state
  const [datasetName, setDatasetName] = useState('Standard Benchmark Set');
  const [randomSeed, setRandomSeed] = useState(42);
  const [totalSamples, setTotalSamples] = useState(60);
  const [cleanRatio, setCleanRatio] = useState(0.5);
  const [includeSharedDomain, setIncludeSharedDomain] = useState(true);
  const [includeTypoMarkers, setIncludeTypoMarkers] = useState(true);
  const [includeNearDuplicates, setIncludeNearDuplicates] = useState(true);
  const [includeVelocity, setIncludeVelocity] = useState(true);

  // Upload state
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadErrors, setUploadErrors] = useState<string[]>([]);

  if (!isOpen) return null;

  const handleGenerateSynthetic = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      const res = await fetch(apiUrl('/api/v1/benchmarks/generate'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          suite_id: suiteId,
          dataset_name: datasetName,
          version: 'v1.0',
          random_seed: randomSeed,
          total_samples: totalSamples,
          clean_ratio: cleanRatio,
          include_shared_domain_negatives: includeSharedDomain,
          include_typo_markers: includeTypoMarkers,
          include_near_duplicates: includeNearDuplicates,
          include_velocity_anomalies: includeVelocity,
          include_missing_timestamps: true,
          save_to_suite: true,
        }),
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || 'Failed to generate benchmark dataset.');
      }

      const data = await res.json();
      setLoading(false);
      onSuccess(data.dataset_id);
      onClose();
    } catch (err: any) {
      setError(err.message || 'Generation failed.');
      setLoading(false);
    }
  };

  const handleUploadCustom = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!uploadFile) {
      setError('Please select a CSV or JSONL file to upload.');
      return;
    }
    setLoading(true);
    setError(null);
    setUploadErrors([]);

    const formData = new FormData();
    formData.append('file', uploadFile);

    try {
      const targetSuiteId = suiteId || 'default';
      const res = await fetch(
        apiUrl(`/api/v1/benchmarks/${targetSuiteId}/datasets/upload?dataset_name=${encodeURIComponent(uploadFile.name)}`),
        {
          method: 'POST',
          body: formData,
        }
      );

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        if (errData.detail && errData.detail.errors) {
          setUploadErrors(errData.detail.errors);
          throw new Error('Dataset validation failed with row-level errors.');
        }
        throw new Error(errData.detail || 'Upload failed.');
      }

      const data = await res.json();
      setLoading(false);
      onSuccess(data.id);
      onClose();
    } catch (err: any) {
      setError(err.message || 'Upload failed.');
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-[#1C1917]/50 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-[#FAF8F5] border border-[#E8DEC8] rounded-xl max-w-2xl w-full max-h-[90vh] flex flex-col shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="px-6 py-4 border-b border-[#E8DEC8] flex items-center justify-between bg-white">
          <div>
            <h2 className="text-base font-semibold text-[#1C1917] font-editorial">
              Create Ground-Truth Benchmark Dataset
            </h2>
            <p className="text-xs text-[#78716C] mt-0.5">
              Generate scientifically controlled synthetic test fixtures or upload labeled audit datasets.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1 rounded text-[#78716C] hover:text-[#1C1917] hover:bg-[#F4EFEA] transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Tab Switcher */}
        <div className="flex border-b border-[#E8DEC8] bg-[#FAF7F2] px-6">
          <button
            type="button"
            onClick={() => { setActiveTab('synthetic'); setError(null); }}
            className={`py-3 px-4 text-xs font-mono font-medium border-b-2 -mb-px flex items-center gap-2 transition-colors ${
              activeTab === 'synthetic'
                ? 'border-[#B8860B] text-[#B8860B] bg-white'
                : 'border-transparent text-[#78716C] hover:text-[#1C1917]'
            }`}
          >
            <Sparkles className="w-3.5 h-3.5" />
            Deterministic Synthetic Generator
          </button>
          <button
            type="button"
            onClick={() => { setActiveTab('upload'); setError(null); }}
            className={`py-3 px-4 text-xs font-mono font-medium border-b-2 -mb-px flex items-center gap-2 transition-colors ${
              activeTab === 'upload'
                ? 'border-[#B8860B] text-[#B8860B] bg-white'
                : 'border-transparent text-[#78716C] hover:text-[#1C1917]'
            }`}
          >
            <UploadCloud className="w-3.5 h-3.5" />
            Upload Labeled CSV / JSONL
          </button>
        </div>

        {/* Form Body */}
        <div className="p-6 overflow-y-auto space-y-4">
          {error && (
            <div className="p-3 bg-[#FDF4F4] rounded border border-[#F5CACA] text-xs text-[#8A1F1F] flex items-start gap-2">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <div>{error}</div>
            </div>
          )}

          {uploadErrors.length > 0 && (
            <div className="p-3 bg-[#FFF9F2] rounded border border-[#FBE0C2] text-xs text-[#944D00] space-y-1">
              <div className="font-semibold">Row Validation Errors:</div>
              <ul className="list-disc pl-4 space-y-0.5 text-[11px] font-mono">
                {uploadErrors.slice(0, 10).map((err, i) => (
                  <li key={i}>{err}</li>
                ))}
                {uploadErrors.length > 10 && (
                  <li>...and {uploadErrors.length - 10} more row errors.</li>
                )}
              </ul>
            </div>
          )}

          {activeTab === 'synthetic' ? (
            <form onSubmit={handleGenerateSynthetic} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-mono text-[#78716C] uppercase mb-1">
                    Dataset Name
                  </label>
                  <input
                    type="text"
                    value={datasetName}
                    onChange={(e) => setDatasetName(e.target.value)}
                    required
                    className="w-full text-xs font-mono p-2 border border-[#E8DEC8] rounded bg-white text-[#1C1917] focus:outline-none focus:border-[#B8860B]"
                  />
                </div>
                <div>
                  <label className="block text-xs font-mono text-[#78716C] uppercase mb-1">
                    Random Seed (Reproducibility)
                  </label>
                  <input
                    type="number"
                    value={randomSeed}
                    onChange={(e) => setRandomSeed(parseInt(e.target.value) || 0)}
                    required
                    className="w-full text-xs font-mono p-2 border border-[#E8DEC8] rounded bg-white text-[#1C1917] focus:outline-none focus:border-[#B8860B]"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-mono text-[#78716C] uppercase mb-1">
                    Total Sample Count ({totalSamples})
                  </label>
                  <input
                    type="range"
                    min="20"
                    max="500"
                    step="10"
                    value={totalSamples}
                    onChange={(e) => setTotalSamples(parseInt(e.target.value))}
                    className="w-full accent-[#B8860B]"
                  />
                  <span className="text-[11px] text-[#78716C] font-mono">20 to 500 records</span>
                </div>
                <div>
                  <label className="block text-xs font-mono text-[#78716C] uppercase mb-1">
                    Clean Proportion ({(cleanRatio * 100).toFixed(0)}% Clean)
                  </label>
                  <input
                    type="range"
                    min="0.2"
                    max="0.8"
                    step="0.05"
                    value={cleanRatio}
                    onChange={(e) => setCleanRatio(parseFloat(e.target.value))}
                    className="w-full accent-[#B8860B]"
                  />
                  <span className="text-[11px] text-[#78716C] font-mono">
                    {Math.round(totalSamples * cleanRatio)} clean / {totalSamples - Math.round(totalSamples * cleanRatio)} contaminated
                  </span>
                </div>
              </div>

              {/* Contamination Category Checkboxes */}
              <div className="pt-2 border-t border-[#E8DEC8]">
                <span className="block text-xs font-mono text-[#78716C] uppercase mb-2">
                  Scenarios & Negative Controls Included
                </span>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs font-mono">
                  <label className="flex items-center gap-2 text-[#44403C]">
                    <input
                      type="checkbox"
                      checked={includeSharedDomain}
                      onChange={(e) => setIncludeSharedDomain(e.target.checked)}
                      className="rounded text-[#B8860B] focus:ring-[#B8860B]"
                    />
                    <span>Shared Domain Negative Controls</span>
                  </label>
                  <label className="flex items-center gap-2 text-[#44403C]">
                    <input
                      type="checkbox"
                      checked={includeTypoMarkers}
                      onChange={(e) => setIncludeTypoMarkers(e.target.checked)}
                      className="rounded text-[#B8860B] focus:ring-[#B8860B]"
                    />
                    <span>Typo & Zero-Width Markers</span>
                  </label>
                  <label className="flex items-center gap-2 text-[#44403C]">
                    <input
                      type="checkbox"
                      checked={includeNearDuplicates}
                      onChange={(e) => setIncludeNearDuplicates(e.target.checked)}
                      className="rounded text-[#B8860B] focus:ring-[#B8860B]"
                    />
                    <span>Near-Duplicate Text Variations</span>
                  </label>
                  <label className="flex items-center gap-2 text-[#44403C]">
                    <input
                      type="checkbox"
                      checked={includeVelocity}
                      onChange={(e) => setIncludeVelocity(e.target.checked)}
                      className="rounded text-[#B8860B] focus:ring-[#B8860B]"
                    />
                    <span>Typing Velocity Anomalies</span>
                  </label>
                </div>
              </div>

              <div className="pt-4 border-t border-[#E8DEC8] flex items-center justify-end gap-3">
                <button
                  type="button"
                  onClick={onClose}
                  className="px-4 py-2 border border-[#E8DEC8] text-xs font-mono font-medium rounded text-[#44403C] hover:bg-[#F4EFEA]"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={loading}
                  className="px-4 py-2 bg-[#1C1917] text-[#FAF8F5] text-xs font-mono font-semibold rounded hover:bg-[#292524] transition-colors disabled:opacity-50"
                >
                  {loading ? 'Generating...' : 'Generate & Save Benchmark'}
                </button>
              </div>
            </form>
          ) : (
            <form onSubmit={handleUploadCustom} className="space-y-4">
              <div className="p-6 border-2 border-dashed border-[#E8DEC8] rounded-lg text-center bg-[#FAF7F2] hover:bg-[#F4EFEA]/80 transition-colors">
                <UploadCloud className="w-8 h-8 text-[#B8860B] mx-auto mb-2" />
                <div className="text-xs font-mono text-[#1C1917] font-semibold">
                  Drag and drop benchmark file, or browse
                </div>
                <div className="text-[11px] text-[#78716C] mt-1">
                  Accepts .csv or .jsonl up to 10 MB. Must include `task_id`, `worker_id`, `prompt`, `answer`, and `is_contaminated`.
                </div>
                <input
                  type="file"
                  accept=".csv,.jsonl,.json"
                  onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
                  className="mt-3 block mx-auto text-xs font-mono text-[#78716C]"
                />
              </div>

              {uploadFile && (
                <div className="p-3 bg-white rounded border border-[#E8DEC8] flex items-center justify-between text-xs font-mono">
                  <div className="flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4 text-[#2D5A27]" />
                    <span className="font-semibold text-[#1C1917]">{uploadFile.name}</span>
                    <span className="text-[#78716C]">({(uploadFile.size / 1024).toFixed(1)} KB)</span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setUploadFile(null)}
                    className="text-[#8A1F1F] hover:underline"
                  >
                    Remove
                  </button>
                </div>
              )}

              <div className="pt-4 border-t border-[#E8DEC8] flex items-center justify-end gap-3">
                <button
                  type="button"
                  onClick={onClose}
                  className="px-4 py-2 border border-[#E8DEC8] text-xs font-mono font-medium rounded text-[#44403C] hover:bg-[#F4EFEA]"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={loading || !uploadFile}
                  className="px-4 py-2 bg-[#1C1917] text-[#FAF8F5] text-xs font-mono font-semibold rounded hover:bg-[#292524] transition-colors disabled:opacity-50"
                >
                  {loading ? 'Uploading & Validating...' : 'Validate & Upload'}
                </button>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
};
