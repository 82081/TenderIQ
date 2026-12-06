
import { useState } from "react";
import {
  analyzeTender,
  downloadTenderReport,
} from "../api";
import {
  FileText,
  FileSpreadsheet,
  Upload,
  Search,
  Download,
  CheckCircle2,
  AlertTriangle,
  LoaderCircle,
} from "lucide-react";

const documentTypes = [
  {
    key: "originalTender",
    label: "Original Tender",
    description: "Original tender specification PDF",
    accept: ".pdf",
    icon: FileText,
  },
  {
    key: "boq",
    label: "Bill of Quantities (BOQ)",
    description: "BOQ Excel workbook",
    accept: ".xlsx,.xlsm",
    icon: FileSpreadsheet,
  },
  {
    key: "corrigendum",
    label: "Corrigendum",
    description: "Tender amendment PDF",
    accept: ".pdf",
    icon: FileText,
  },
];

const MAX_FILE_SIZE = 25 * 1024 * 1024;

export default function TenderUpload({
  onAnalysisComplete,
  onFilesChange,
}) {
  const [files, setFiles] = useState({
    originalTender: null,
    boq: null,
    corrigendum: null,
  });

  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [downloading, setDownloading] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const allFilesSelected = Object.values(files).every(Boolean);

  const handleFileChange = (key, file) => {
    setError("");
    setSuccess("");
    setReport(null);

    onAnalysisComplete?.(null, null);

    if (!file) return;

    if (file.size === 0) {
      setError("The selected file is empty.");
      return;
    }

    if (file.size > MAX_FILE_SIZE) {
      setError(`${file.name} exceeds the 25 MB limit.`);
      return;
    }

    const extension = file.name.split(".").pop().toLowerCase();

    const allowedExtensions =
      key === "boq" ? ["xlsx", "xlsm"] : ["pdf"];

    if (!allowedExtensions.includes(extension)) {
      setError(
        key === "boq"
          ? "Please select an Excel BOQ file (.xlsx or .xlsm)."
          : "Please select a PDF document."
      );
      return;
    }

    const updatedFiles = {
      ...files,
      [key]: file,
    };

    setFiles(updatedFiles);
    onFilesChange?.(updatedFiles);
  };

  const handleAnalyze = async () => {
    if (!allFilesSelected) {
      setError("Please select all three required documents.");
      return;
    }

    setLoading(true);
    setError("");
    setSuccess("");
    setReport(null);

    try {
      const response = await analyzeTender(files);

      if (!response.report) {
        throw new Error("The backend returned an empty report.");
      }

      setReport(response.report);

      onAnalysisComplete?.(response.report, files);

      setSuccess("Tender analysis completed successfully.");
    } catch (err) {
      setError(err.message || "Unable to analyze tender documents.");
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = async (format) => {
    if (!allFilesSelected) {
      setError("Please select all three required documents.");
      return;
    }

    setDownloading(format);
    setError("");

    try {
      await downloadTenderReport(files, format);
    } catch (err) {
      setError(
        err.message ||
          `Unable to download ${format.toUpperCase()} report.`
      );
    } finally {
      setDownloading("");
    }
  };

  const summary = report?.amendment_summary;
  const comparisons = report?.comparison_details || [];

  return (
    <section className="page-content">
      <div className="page-heading">
        <div>
          <div className="eyebrow">WORKSPACE / DOCUMENTS</div>
          <h1>Tender document analysis</h1>
          <p>
            Upload the original tender, BOQ, and corrigendum
            to generate an evidence-based comparison report.
          </p>
        </div>
      </div>

      <article className="panel page-panel">
        <div className="panel-header">
          <div>
            <h2>Required documents</h2>
            <p>Select each document in its correct category.</p>
          </div>
          <Upload size={22} />
        </div>

        <div className="tender-upload-grid">
          {documentTypes.map((item) => {
            const Icon = item.icon;
            const selectedFile = files[item.key];

            return (
              <div className="tender-file-card" key={item.key}>
                <div className="tender-file-icon">
                  <Icon size={23} />
                </div>

                <div className="tender-file-content">
                  <strong>{item.label}</strong>
                  <p>{item.description}</p>

                  {selectedFile ? (
                    <div className="tender-selected-file">
                      <CheckCircle2 size={15} />
                      <span title={selectedFile.name}>
                        {selectedFile.name}
                      </span>
                    </div>
                  ) : (
                    <span className="tender-file-empty">
                      No file selected
                    </span>
                  )}

                  <label className="secondary-button tender-file-button">
                    <Upload size={15} />
                    {selectedFile ? "Change file" : "Choose file"}

                    <input
                      type="file"
                      accept={item.accept}
                      hidden
                      onChange={(event) => {
                        handleFileChange(
                          item.key,
                          event.target.files?.[0]
                        );

                        event.target.value = "";
                      }}
                    />
                  </label>
                </div>
              </div>
            );
          })}
        </div>

        <p className="info-note">
          Supported formats: PDF and Excel. Maximum file size:
          25 MB per document.
        </p>

        {error && (
          <div className="tender-message tender-error" role="alert">
            <AlertTriangle size={18} />
            {error}
          </div>
        )}

        {success && (
          <div className="tender-message tender-success" role="status">
            <CheckCircle2 size={18} />
            {success}
          </div>
        )}

        <button
          className="primary-button"
          onClick={handleAnalyze}
          disabled={!allFilesSelected || loading}
        >
          {loading ? (
            <>
              <LoaderCircle
                size={17}
                className="tender-spinner"
              />
              Analyzing documents...
            </>
          ) : (
            <>
              <Search size={17} />
              Analyze tender documents
            </>
          )}
        </button>
      </article>

      {report && (
        <>
          <article className="panel page-panel">
            <div className="panel-header">
              <div>
                <h2>Analysis summary</h2>
                <p>
                  Generated{" "}
                  {new Date(report.generated_at).toLocaleString()}
                </p>
              </div>
              <CheckCircle2 size={22} />
            </div>

            <div className="stats-grid compact-stats">
              <article className="stat-card">
                <div className="stat-value">
                  {report.boq_summary?.total_items ?? 0}
                </div>
                <div className="stat-label">
                  BOQ items extracted
                </div>
              </article>

              <article className="stat-card">
                <div className="stat-value">
                  {report.technical_requirements?.total_fields_extracted ?? 0}
                </div>
                <div className="stat-label">
                  Technical fields
                </div>
              </article>

              <article className="stat-card">
                <div className="stat-value">
                  {summary?.total_amendments ?? 0}
                </div>
                <div className="stat-label">
                  Amendments found
                </div>
              </article>

              <article className="stat-card">
                <div className="stat-value">
                  {summary?.verified_matches ?? 0}
                </div>
                <div className="stat-label">
                  Verified matches
                </div>
              </article>
            </div>

            <div className="panel-header">
              <div>
                <h2>Amendment comparison</h2>
                <p>
                  Actual records returned by the analysis backend.
                </p>
              </div>
            </div>

            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>REFERENCE</th>
                    <th>PARAMETER</th>
                    <th>ORIGINAL</th>
                    <th>REVISED</th>
                    <th>STATUS</th>
                  </tr>
                </thead>

                <tbody>
                  {comparisons.map((item, index) => {
                    const verified =
                      item.verification_status === "verified_match";

                    return (
                      <tr
                        key={`${item.reference}-${item.parameter}-${index}`}
                      >
                        <td>{item.reference}</td>

                        <td className="parameter-name">
                          {item.parameter}
                        </td>

                        <td>{item.original_value ?? "—"}</td>

                        <td className="revised-value">
                          {item.revised_value ?? "—"}
                        </td>

                        <td>
                          <span
                            className={`status-pill ${
                              verified ? "verified" : "review"
                            }`}
                          >
                            {verified ? (
                              <CheckCircle2 size={13} />
                            ) : (
                              <AlertTriangle size={13} />
                            )}

                            {verified
                              ? "Verified Match"
                              : "Needs Review"}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>

              {comparisons.length === 0 && (
                <div className="empty-state">
                  No comparison records were returned.
                </div>
              )}
            </div>

            <p className="info-note">
              {report.review_notice}
            </p>
          </article>

          <article className="panel page-panel">
            <div className="panel-header">
              <div>
                <h2>Export analysis report</h2>
                <p>
                  Download the report generated from your documents.
                </p>
              </div>
              <Download size={22} />
            </div>

            <div className="report-download-actions">
              <button
                className="primary-button"
                disabled={Boolean(downloading)}
                onClick={() => handleDownload("pdf")}
              >
                <Download size={16} />
                {downloading === "pdf"
                  ? "Preparing PDF..."
                  : "Download PDF"}
              </button>

              <button
                className="secondary-button"
                disabled={Boolean(downloading)}
                onClick={() => handleDownload("json")}
              >
                <Download size={16} />
                {downloading === "json"
                  ? "Preparing JSON..."
                  : "Download JSON"}
              </button>
            </div>
          </article>
        </>
      )}
    </section>
  );
}
