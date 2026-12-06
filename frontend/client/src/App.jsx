
import { useEffect, useRef, useState } from "react";
import {
  LayoutDashboard,
  Files,
  GitCompareArrows,
  FileText,
  Settings,
  Search,
  Bell,
  Upload,
  ArrowUpRight,
  Clock3,
  CheckCircle2,
  AlertTriangle,
  Activity,
  Menu,
  ChevronRight,
  ShieldCheck,
  FileSpreadsheet,
  FileCheck2,
  Download,
  SlidersHorizontal,
  Users,
  LockKeyhole,
  Server,
  CircleHelp,
  UserRound,
  ListChecks,
} from "lucide-react";

import "./App.css";
import TenderUpload from "./components/TenderUpload.jsx";
import { downloadTenderReport, getAnalysisHistory, getAnalysisById } from "./api";

const navigation = [
  { label: "Overview", icon: LayoutDashboard },
  { label: "Documents", icon: Files },
  { label: "BOQ Items", icon: ListChecks },
  { label: "Amendment Analysis", icon: GitCompareArrows },
  { label: "Reports", icon: FileText },
];

const fallbackAmendments = [
  { name: "Rated head", original: "68 m", revised: "72 m", status: "Verified Match", type: "verified" },
  { name: "Operating head range", original: "64–72 m", revised: "68–76 m", status: "Verified Match", type: "verified" },
  { name: "Dosing capacity", original: "0–250 LPH", revised: "0–315 LPH", status: "Verified Match", type: "verified" },
  { name: "MBR Full Supply Level", original: "RL 312.00", revised: "RL 316.00", status: "Needs Review", type: "review" },
];

function getGreeting() {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 17) return "Good afternoon";
  return "Good evening";
}

function displayValue(value) {
  if (value === null || value === undefined || value === "") {
    return "Ã¢â‚¬â€";
  }
  return String(value);
}

function App() {
  const [activePage, setActivePage] = useState("Overview");
  const [pageKey, setPageKey] = useState(0);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");
  const [boqSearchTerm, setBoqSearchTerm] = useState("");
  const [settingsSaved, setSettingsSaved] = useState(false);

  const [analysisReport, setAnalysisReport] = useState(null);
  const [analysisFiles, setAnalysisFiles] = useState(null);
  const [reportDownloading, setReportDownloading] = useState("");
  const [reportError, setReportError] = useState("");
  const [analysisHistory, setAnalysisHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState("");
  const [openingHistoryId, setOpeningHistoryId] = useState("");

  const fileInputRef = useRef(null);
  const refreshAnalysisHistory = async () => {
    setHistoryLoading(true);
    setHistoryError("");

    try {
      const result = await getAnalysisHistory();
      setAnalysisHistory(
        Array.isArray(result) ? result : result.analyses || []
      );
    } catch (error) {
      setHistoryError(error.message || "Unable to load saved analyses.");
    } finally {
      setHistoryLoading(false);
    }
  };

  useEffect(() => {
    refreshAnalysisHistory();
  }, []);
  const handleOpenHistoryRecord = async (analysisId) => {
    setOpeningHistoryId(analysisId);
    setHistoryError("");
    setReportError("");

    try {
      const result = await getAnalysisById(analysisId);

      if (!result || !result.report) {
        throw new Error("Saved report data was not found.");
      }

      const report = result.report;

      setAnalysisReport(report);
      setAnalysisFiles(null);
      setBoqSearchTerm("");
      setSearchTerm("");

      setActivePage("Reports");
      setPageKey((key) => key + 1);
      setSidebarOpen(false);

    } catch (error) {
      console.error("Error opening saved report:", error);
      setHistoryError(
        error.message || "Unable to open this saved report."
      );
    } finally {
      setOpeningHistoryId("");
    }
  };

  const openPage = (page) => {
    if (page !== activePage) {
      setActivePage(page);
      setPageKey((key) => key + 1);
    }
    setSidebarOpen(false);
  };

  const handleAnalysisComplete = (report, files) => {
    setAnalysisReport(report);
    setAnalysisFiles(files);
    setReportError("");
    setBoqSearchTerm("");
  };

  const handleFilesChange = (files) => {
    setAnalysisFiles(files);
    setAnalysisReport(null);
    setReportError("");
  };

  const handleReportDownload = async (format) => {
    if (!analysisFiles || !analysisReport) {
      setReportError("Please upload and analyze all three tender documents first.");
      return;
    }

    setReportDownloading(format);
    setReportError("");

    try {
      await downloadTenderReport(analysisFiles, format);
    } catch (error) {
      setReportError(error.message || `Unable to download ${format.toUpperCase()} report.`);
    } finally {
      setReportDownloading("");
    }
  };

  const actualComparisons = analysisReport?.comparison_details || [];
  const amendmentSummary = analysisReport?.amendment_summary;
  const boqItems = analysisReport?.boq_summary?.items || [];

  const amendments = analysisReport
    ? actualComparisons.map((item) => ({
        name: item.parameter || "Unnamed parameter",
        original: item.original_value ?? "Ã¢â‚¬â€",
        revised: item.revised_value ?? "Ã¢â‚¬â€",
        status: item.verification_status === "verified_match" ? "Verified Match" : "Needs Review",
        type: item.verification_status === "verified_match" ? "verified" : "review",
        reference: item.reference,
      }))
    : fallbackAmendments;

  const filteredAmendments = amendments.filter((item) =>
    `${item.name} ${item.original} ${item.revised} ${item.status}`
      .toLowerCase()
      .includes(searchTerm.toLowerCase())
  );

  const filteredBoqItems = boqItems.filter((item) => {
    const searchableText = [
      item.item_no,
      item.section?.code,
      item.section?.name,
      item.description,
      item.unit,
      item.quantity,
      item.reference,
      item.rate,
      item.amount,
    ].join(" ").toLowerCase();

    return searchableText.includes(boqSearchTerm.toLowerCase());
  });

  const renderStatus = (item) => (
    <span className={`status-pill ${item.type}`}>
      {item.type === "verified" ? <CheckCircle2 size={13} /> : <AlertTriangle size={13} />}
      {item.status}
    </span>
  );

  const renderOverview = () => {
    const stats = [
      {
        label: "BOQ Items Extracted",
        value: analysisReport ? analysisReport.boq_summary?.total_items ?? 0 : "31",
        detail: analysisReport ? "From uploaded BOQ" : "Across 7 sections",
        icon: FileSpreadsheet,
        color: "blue",
      },
      {
        label: "Technical Fields",
        value: analysisReport ? analysisReport.technical_requirements?.total_fields_extracted ?? 0 : "14",
        detail: analysisReport ? "Extracted technical fields" : "From DS-02 and DS-04",
        icon: FileCheck2,
        color: "purple",
      },
      {
        label: "Amendments Found",
        value: analysisReport ? amendmentSummary?.total_amendments ?? 0 : "07",
        detail: analysisReport ? "From uploaded corrigendum" : "From corrigendum",
        icon: GitCompareArrows,
        color: "orange",
      },
      {
        label: "Verified Matches",
        value: analysisReport ? amendmentSummary?.verified_matches ?? 0 : "03",
        detail: analysisReport ? `${amendmentSummary?.needs_review ?? 0} require review` : "4 require review",
        icon: ShieldCheck,
        color: "green",
      },
    ];

    return (
      <>
        <section className="welcome-section">
          <div>
            <div className="eyebrow">TENDER INTELLIGENCE PLATFORM</div>
            <h1>{getGreeting()}, Administrator</h1>
            <p>Your tender workspace at a glance. Review requirements, track amendments, and manage tender documents.</p>
          </div>
          <button className="primary-button" onClick={() => openPage("Documents")}>
            <Upload size={17} /> Upload documents
          </button>
        </section>

        <section className="tender-banner">
          <div className="banner-icon"><FileText size={24} /></div>
          <div className="banner-details">
            <span>ACTIVE TENDER ANALYSIS</span>
            <h3>45 MLD Water Treatment Plant</h3>
            <p>
              Tender No. DMC/WSSD/WTP-45/2026-27/14
              <span className="banner-divider"> Ã¢â‚¬Â¢ </span>
              Devgarh Municipal Corporation
            </p>
          </div>
          <div className="banner-tag">
            <span className="status-dot" />
            {analysisReport ? "Analysis completed" : "Awaiting analysis"}
          </div>
        </section>

        <section className="section-heading">
          <div><h2>Analysis overview</h2><p>Key metrics from your latest tender analysis</p></div>
          <span className="updated-label"><Clock3 size={14} /> {analysisReport ? "Latest analysis" : "Sample overview"}</span>
        </section>

        <section className="stats-grid">
          {stats.map((stat) => {
            const Icon = stat.icon;
            return (
              <article className="stat-card" key={stat.label}>
                <div className="stat-top">
                  <div className={`stat-icon ${stat.color}`}><Icon size={20} /></div>
                  <ArrowUpRight size={17} className="stat-arrow" />
                </div>
                <div className="stat-value">{stat.value}</div>
                <div className="stat-label">{stat.label}</div>
                <div className="stat-detail">{stat.detail}</div>
              </article>
            );
          })}
        </section>

        <section className="content-grid">
          <article className="panel amendment-panel">
            <div className="panel-header">
              <div><h2>Amendment comparison</h2><p>Original requirements versus revised values</p></div>
              <button className="text-button" onClick={() => openPage("Amendment Analysis")}>
                View all <ArrowUpRight size={15} />
              </button>
            </div>
            <div className="table-wrap">
              <table>
                <thead><tr><th>PARAMETER</th><th>ORIGINAL</th><th>REVISED</th><th>STATUS</th></tr></thead>
                <tbody>
                  {amendments.slice(0, 4).map((item, index) => (
                    <tr key={`${item.name}-${index}`}>
                      <td className="parameter-name">{item.name}</td>
                      <td>{item.original}</td>
                      <td className="revised-value">{item.revised}</td>
                      <td>{renderStatus(item)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="panel-footer">
              Showing {Math.min(amendments.length, 4)} of {analysisReport ? amendmentSummary?.total_amendments ?? amendments.length : 7} amendments
              <span>
                {analysisReport
                  ? `${amendmentSummary?.verified_matches ?? 0} verified Ã‚· ${amendmentSummary?.needs_review ?? 0} need review`
                  : "3 verified Ã‚· 4 need review"}
              </span>
            </div>
          </article>

          <article className="panel review-panel">
            <div className="panel-header">
              <div><h2>Review summary</h2><p>Verification status</p></div>
              <ShieldCheck size={20} className="review-shield" />
            </div>
            <div className="review-chart">
              <div className="donut">
                <div className="donut-inner">
                  <strong>{analysisReport ? amendmentSummary?.total_amendments ?? 0 : 7}</strong>
                  <span>Amendments</span>
                </div>
              </div>
            </div>
            <div className="review-legend">
              <div><span className="legend-dot verified-dot" /><span>Verified matches</span><strong>{analysisReport ? amendmentSummary?.verified_matches ?? 0 : 3}</strong></div>
              <div><span className="legend-dot review-dot" /><span>Needs review</span><strong>{analysisReport ? amendmentSummary?.needs_review ?? 0 : 4}</strong></div>
            </div>
            <div className="review-note">
              <AlertTriangle size={16} />
              <p>{analysisReport ? "Review flagged amendments against their original source documents." : "Upload and analyze documents to view actual verification results."}</p>
            </div>
          </article>
        </section>
      </>
    );
  };

  const renderDocuments = () => (
    <TenderUpload
      onAnalysisComplete={handleAnalysisComplete}
      onFilesChange={handleFilesChange}
    />
  );

  const renderBoqItems = () => (
    <section className="page-content">
      <div className="page-heading">
        <div>
          <div className="eyebrow">WORKSPACE / BOQ</div>
          <h1>BOQ item details</h1>
          <p>Review extracted Bill of Quantities records and their source locations.</p>
        </div>
      </div>

      <div className="stats-grid compact-stats">
        <article className="stat-card">
          <div className="stat-value">{analysisReport ? boqItems.length : "Ã¢â‚¬â€"}</div>
          <div className="stat-label">Extracted items</div>
        </article>
        <article className="stat-card">
          <div className="stat-value">{analysisReport ? Object.keys(analysisReport.boq_summary?.sections || {}).length : "Ã¢â‚¬â€"}</div>
          <div className="stat-label">BOQ sections</div>
        </article>
        <article className="stat-card">
          <div className="stat-value">{analysisReport ? boqItems.filter((item) => item.rate !== null && item.rate !== undefined && item.rate !== "").length : "Ã¢â‚¬â€"}</div>
          <div className="stat-label">Items with rate values</div>
        </article>
      </div>

      <article className="panel page-panel">
        <div className="panel-header">
          <div>
            <h2>Extracted BOQ schedule</h2>
            <p>
              {analysisReport
                ? `${boqItems.length} item records returned by the backend`
                : "Upload and analyze documents to load BOQ item details."}
            </p>
          </div>
          <FileSpreadsheet size={22} />
        </div>

        {analysisReport && (
          <>
            <div className="search-box page-search">
              <Search size={17} />
              <input
                value={boqSearchTerm}
                onChange={(event) => setBoqSearchTerm(event.target.value)}
                placeholder="Search item, description, section, or reference..."
              />
            </div>

            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ITEM</th>
                    <th>SECTION</th>
                    <th>DESCRIPTION</th>
                    <th>UNIT</th>
                    <th>QUANTITY</th>
                    <th>REFERENCE</th>
                    <th>RATE</th>
                    <th>AMOUNT</th>
                    <th>SOURCE</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredBoqItems.map((item, index) => (
                    <tr key={`${item.item_no}-${index}`}>
                      <td className="parameter-name">{displayValue(item.item_no)}</td>
                      <td>
                        <strong>{displayValue(item.section?.code)}</strong>
                        <div className="boq-section-name">{displayValue(item.section?.name)}</div>
                      </td>
                      <td className="boq-description">{displayValue(item.description)}</td>
                      <td>{displayValue(item.unit)}</td>
                      <td>{displayValue(item.quantity)}</td>
                      <td>{displayValue(item.reference)}</td>
                      <td>{displayValue(item.rate)}</td>
                      <td>
                        {item.amount !== null && String(item.amount).startsWith("=")
                          ? <span title="Excel formula; calculated value is not available from the extractor">Formula: {item.amount}</span>
                          : displayValue(item.amount)}
                      </td>
                      <td>
                        <span>{displayValue(item.source?.sheet)}</span>
                        <div className="boq-section-name">
                          Row {displayValue(item.source?.row)}
                        </div>
                        <div className="boq-section-name">
                          {displayValue(item.source?.item_cell)} / {displayValue(item.source?.description_cell)}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {filteredBoqItems.length === 0 && (
                <div className="empty-state">No BOQ items match your search.</div>
              )}
            </div>

            <p className="info-note">
              Blank rate and amount fields are shown as unavailable. Excel formulas are displayed as formulas, not as calculated prices.
            </p>
          </>
        )}

        {!analysisReport && (
          <div className="empty-state">
            <FileSpreadsheet size={28} />
            <strong>No BOQ data available yet</strong>
            <p>Open Documents and analyze the original tender, BOQ workbook, and corrigendum.</p>
            <button className="primary-button" onClick={() => openPage("Documents")}>
              <Upload size={16} /> Go to Documents
            </button>
          </div>
        )}
      </article>
    </section>
  );

  const renderAmendments = () => (
    <section className="page-content">
      <div className="page-heading">
        <div>
          <div className="eyebrow">WORKSPACE / ANALYSIS</div>
          <h1>Amendment analysis</h1>
          <p>Compare original tender values with the identified revised values.</p>
        </div>
      </div>

      <div className="stats-grid compact-stats">
        <article className="stat-card"><div className="stat-value">{analysisReport ? amendmentSummary?.total_amendments ?? 0 : "07"}</div><div className="stat-label">Amendments identified</div></article>
        <article className="stat-card"><div className="stat-value">{analysisReport ? amendmentSummary?.verified_matches ?? 0 : "03"}</div><div className="stat-label">Verified matches</div></article>
        <article className="stat-card"><div className="stat-value">{analysisReport ? amendmentSummary?.needs_review ?? 0 : "04"}</div><div className="stat-label">Require review</div></article>
      </div>

      <article className="panel page-panel">
        <div className="panel-header">
          <div>
            <h2>Original versus revised values</h2>
            <p>{analysisReport ? `${actualComparisons.length} comparison records returned by the backend` : "Sample comparison records. Analyze documents to see actual results."}</p>
          </div>
          <SlidersHorizontal size={20} />
        </div>

        <div className="search-box page-search">
          <Search size={17} />
          <input value={searchTerm} onChange={(event) => setSearchTerm(event.target.value)} placeholder="Search parameters or values..." />
        </div>

        <div className="table-wrap">
          <table>
            <thead><tr><th>REFERENCE</th><th>PARAMETER</th><th>ORIGINAL VALUE</th><th>REVISED VALUE</th><th>STATUS</th></tr></thead>
            <tbody>
              {filteredAmendments.map((item, index) => (
                <tr key={`${item.name}-${index}`}>
                  <td>{item.reference || "Ã¢â‚¬â€"}</td>
                  <td className="parameter-name">{item.name}</td>
                  <td>{item.original}</td>
                  <td className="revised-value">{item.revised}</td>
                  <td>{renderStatus(item)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {filteredAmendments.length === 0 && <div className="empty-state">No matching amendment records found.</div>}
        </div>

        {!analysisReport && <p className="info-note">These are sample records. Upload and analyze your documents to replace them with actual backend results.</p>}
        <p className="info-note">A verified match indicates a match against the source record; it does not certify engineering suitability.</p>
      </article>
    </section>
  );

  const renderReports = () => (
    <section className="page-content">
      <div className="page-heading">
        <div><div className="eyebrow">WORKSPACE / REPORTS</div><h1>Analysis reports</h1><p>Access reports generated from your tender analysis.</p></div>
      </div>

      <article className="panel page-panel">
        <div className="panel-header">
          <div><h2>Latest tender report</h2><p>45 MLD Water Treatment Plant</p></div>
          <FileCheck2 size={22} />
        </div>

        {analysisReport ? (
          <>
            <div className="report-card">
              <div className="report-icon"><FileText size={28} /></div>
              <div className="report-details">
                <strong>Tender analysis report</strong>
                <span>Tender No. DMC/WSSD/WTP-45/2026-27/14</span>
                <span>Generated {analysisReport.generated_at ? new Date(analysisReport.generated_at).toLocaleString() : "Successfully"}</span>
              </div>
              <span className="status-pill verified"><CheckCircle2 size={13} /> Generated</span>
            </div>

            <div className="stats-grid compact-stats">
              <article className="stat-card"><div className="stat-value">{analysisReport.boq_summary?.total_items ?? 0}</div><div className="stat-label">BOQ items</div></article>
              <article className="stat-card"><div className="stat-value">{analysisReport.technical_requirements?.total_fields_extracted ?? 0}</div><div className="stat-label">Technical fields</div></article>
              <article className="stat-card"><div className="stat-value">{amendmentSummary?.total_amendments ?? 0}</div><div className="stat-label">Amendments</div></article>
              <article className="stat-card"><div className="stat-value">{amendmentSummary?.verified_matches ?? 0}</div><div className="stat-label">Verified matches</div></article>
            </div>

            <article className="panel page-panel">
              <div className="panel-header">
                <div>
                  <h2>BOQ Details</h2>
                  <p>Extracted bill of quantities and source references</p>
                </div>
                <FileSpreadsheet size={20} />
              </div>

              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>ITEM</th>
                      <th>DESCRIPTION</th>
                      <th>UNIT</th>
                      <th>QUANTITY</th>
                      <th>REFERENCE</th>
                      <th>RATE</th>
                      <th>AMOUNT</th>
                    </tr>
                  </thead>
                  <tbody>
                    {boqItems.map((item, index) => (
                      <tr key={`${item.item_no}-${index}`}>
                        <td>{displayValue(item.item_no)}</td>
                        <td>{displayValue(item.description)}</td>
                        <td>{displayValue(item.unit)}</td>
                        <td>{displayValue(item.quantity)}</td>
                        <td>{displayValue(item.reference)}</td>
                        <td>{displayValue(item.rate)}</td>
                        <td>{displayValue(item.amount)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {boqItems.length === 0 && (
                  <div className="empty-state">No BOQ details available.</div>
                )}
              </div>
            </article>

            <article className="panel page-panel">
              <div className="panel-header">
                <div>
                  <h2>Technical Requirements</h2>
                  <p>Extracted technical fields with source evidence</p>
                </div>
                <FileCheck2 size={20} />
              </div>

              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>DATASHEET</th>
                      <th>PARAMETER</th>
                      <th>EXTRACTED VALUE</th>
                      <th>SOURCE PAGE</th>
                      <th>EVIDENCE</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(analysisReport.technical_requirements?.requirements || []).map((item, index) => (
                      <tr key={`${item.datasheet}-${item.parameter}-${index}`}>
                        <td>{displayValue(item.datasheet)}</td>
                        <td className="parameter-name">{displayValue(item.parameter)}</td>
                        <td>{displayValue(item.value)}</td>
                        <td>{displayValue(item.source?.page)}</td>
                        <td>{displayValue(item.source?.evidence)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </article>

            <article className="panel page-panel">
              <div className="panel-header">
                <div>
                  <h2>Amendment Comparison</h2>
                  <p>Original tender values compared with revised values</p>
                </div>
                <GitCompareArrows size={20} />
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
                      <th>AFFECTED BOQ ITEMS</th>
                      <th>EVIDENCE</th>
                    </tr>
                  </thead>
                  <tbody>
                    {actualComparisons.map((item, index) => (
                      <tr key={`${item.reference}-${item.parameter}-${index}`}>
                        <td>{displayValue(item.reference)}</td>
                        <td className="parameter-name">{displayValue(item.parameter)}</td>
                        <td>{displayValue(item.original_value)}</td>
                        <td className="revised-value">{displayValue(item.revised_value)}</td>
                        <td>{item.verification_status === "verified_match" ? (
                          <span className="status-pill verified">Verified Match</span>
                        ) : (
                          <span className="status-pill review">Needs Review</span>
                        )}</td>
                        <td>{(item.affected_boq_items || []).map((boq) => boq.item_no).join(", ") || "—"}</td>
                        <td>{displayValue(item.evidence)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </article>

            <div className="report-download-actions">
              <button className="primary-button" disabled={Boolean(reportDownloading)} onClick={() => handleReportDownload("pdf")}>
                <Download size={16} /> {reportDownloading === "pdf" ? "Preparing PDF..." : "Download PDF"}
              </button>
              <button className="secondary-button" disabled={Boolean(reportDownloading)} onClick={() => handleReportDownload("json")}>
                <Download size={16} /> {reportDownloading === "json" ? "Preparing JSON..." : "Download JSON"}
              </button>
            </div>
          </>
        ) : (
          <div className="empty-state">
            <FileText size={28} />
            <strong>No analysis report available</strong>
            <p>Open Documents, upload all three tender files, and analyze them to generate a report.</p>
            <button className="primary-button" onClick={() => openPage("Documents")}><Upload size={16} /> Go to Documents</button>
          </div>
        )}

        {reportError && <div className="tender-message tender-error" role="alert"><AlertTriangle size={18} />{reportError}</div>}
        <p className="info-note">Reports are generated by the existing backend export endpoints.</p>
      </article>

      <article className="panel page-panel">
        <div className="panel-header">
          <div>
            <h2>Saved analysis history</h2>
            <p>Previously analyzed tender documents stored in the backend.</p>
          </div>
          <button
            className="secondary-button"
            onClick={refreshAnalysisHistory}
            disabled={historyLoading}
          >
            {historyLoading ? "Refreshing..." : "Refresh"}
          </button>
        </div>

        {historyError && (
          <div className="tender-message tender-error" role="alert">
            <AlertTriangle size={18} /> {historyError}
          </div>
        )}

        {historyLoading && analysisHistory.length === 0 ? (
          <div className="empty-state">Loading saved analyses...</div>
        ) : analysisHistory.length > 0 ? (
          <div className="history-list">
            {analysisHistory.map((record) => (
              <div className="settings-row" key={record.analysis_id}>
                <div>
                  <strong>{record.report_title || "Tender analysis report"}</strong>
                  <p>
                    Saved: {record.created_at
                      ? new Date(record.created_at).toLocaleString()
                      : "Date unavailable"}
                  </p>
                  <p>BOQ: {record.boq_filename || "Not available"}</p>
                  <p>Corrigendum: {record.corrigendum_filename || "Not available"}</p>
                  <p>Original tender: {record.original_tender_filename || "Not available"}</p>
                </div>
                <button
                  className="primary-button"
                  disabled={Boolean(openingHistoryId)}
                  onClick={() => handleOpenHistoryRecord(record.analysis_id)}
                >
                  {openingHistoryId === record.analysis_id ? "Opening..." : "View Report"}
                </button>
              </div>
            ))}
          </div>
        ) : (
          !historyLoading && (
            <div className="empty-state">
              <FileText size={28} />
              <strong>No saved analyses found</strong>
              <p>Analyze your tender documents to save a report here.</p>
            </div>
          )
        )}
      </article>
    </section>
  );

  const renderSettings = () => (
    <section className="page-content">
      <div className="page-heading">
        <div><div className="eyebrow">WORKSPACE / SETTINGS</div><h1>Settings</h1><p>Manage your TenderIQ workspace preferences.</p></div>
      </div>
      <article className="panel page-panel">
        <div className="panel-header"><div><h2>Workspace configuration</h2><p>Current application environment</p></div><Settings size={22} /></div>
        <div className="settings-row"><div><strong>Application name</strong><p>TenderIQ Ã¢â‚¬â€ Intelligent Tender Analysis</p></div></div>
        <div className="settings-row"><div><strong>Frontend framework</strong><p>React + Vite</p></div></div>
        <div className="settings-row"><div><strong>Backend framework</strong><p>FastAPI</p></div></div>
        <div className="settings-row"><div><strong>Workspace role</strong><p>Administrator</p></div></div>
        <button className="primary-button" onClick={() => setSettingsSaved(true)}>Save preferences</button>
        {settingsSaved && <p className="success-message">Workspace preferences confirmed for this session.</p>}
      </article>
    </section>
  );

  const renderAdmin = () => (
    <section className="page-content">
      <div className="page-heading">
        <div><div className="eyebrow">WORKSPACE / ADMINISTRATION</div><h1>Administrator</h1><p>Workspace profile and application administration.</p></div>
        <span className="admin-role"><ShieldCheck size={15} /> Workspace administrator</span>
      </div>

      <div className="admin-welcome panel">
        <div className="admin-avatar"><ShieldCheck size={27} /></div>
        <div><div className="eyebrow">CURRENT PROFILE</div><h2>Administrator</h2><p>TenderIQ Workspace Ã‚· Local profile</p></div>
      </div>

      <div className="admin-grid">
        <article className="admin-card"><div className="admin-card-icon"><Users size={21} /></div><h3>Workspace members</h3><p>User management can be added when authentication is implemented.</p><span className="coming-soon">Planned capability</span></article>
        <article className="admin-card"><div className="admin-card-icon"><LockKeyhole size={21} /></div><h3>Access control</h3><p>Role-based permissions are not configured in this local prototype.</p><span className="coming-soon">Not configured</span></article>
        <article className="admin-card"><div className="admin-card-icon"><Server size={21} /></div><h3>Service configuration</h3><p>Frontend: React + Vite. Backend: FastAPI.</p><span className="coming-soon">Local environment</span></article>
        <article className="admin-card"><div className="admin-card-icon"><CircleHelp size={21} /></div><h3>Administration guide</h3><p>Administrative controls will be enabled in a later implementation step.</p><span className="coming-soon">Planned capability</span></article>
      </div>
    </section>
  );

  const pageRenderers = {
    Overview: renderOverview,
    Documents: renderDocuments,
    "BOQ Items": renderBoqItems,
    "Amendment Analysis": renderAmendments,
    Reports: renderReports,
    Administrator: renderAdmin,
    Settings: renderSettings,
  };

  return (
    <div className="app-shell">
      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark">T</div>
          <div><h2>TenderIQ</h2><span>INTELLIGENT TENDER ANALYSIS</span></div>
        </div>

        <div className="workspace-label">WORKSPACE</div>

        <nav className="navigation">
          {navigation.map((item) => {
            const Icon = item.icon;
            const active = activePage === item.label;
            return (
              <button key={item.label} className={`nav-item ${active ? "active" : ""}`} onClick={() => openPage(item.label)}>
                <Icon size={19} /><span>{item.label}</span>{active && <ChevronRight size={16} className="nav-arrow" />}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-bottom">
          <div className="system-card">
            <div className="system-heading"><Activity size={16} />System status</div>
            <div className="system-status"><span className="status-dot" />Backend configured</div>
            <p>FastAPI service</p>
          </div>

          <button className={`nav-item ${activePage === "Administrator" ? "active" : ""}`} onClick={() => openPage("Administrator")}>
            <UserRound size={19} /><span>Administrator</span>
          </button>

          <button className={`nav-item settings-item ${activePage === "Settings" ? "active" : ""}`} onClick={() => openPage("Settings")}>
            <Settings size={19} /><span>Settings</span>
          </button>

          <div className="profile">
            <div className="avatar">A</div>
            <div className="profile-info"><strong>Administrator</strong><span>TenderIQ Workspace</span></div>
          </div>
        </div>
      </aside>

      {sidebarOpen && <button className="mobile-overlay" onClick={() => setSidebarOpen(false)} aria-label="Close navigation" />}

      <main className="main-content">
        <header className="topbar">
          <div className="topbar-left">
            <button className="menu-button" onClick={() => setSidebarOpen(!sidebarOpen)} aria-label="Toggle navigation"><Menu size={21} /></button>
            <div className="breadcrumb">Workspace <ChevronRight size={15} /> <strong>{activePage}</strong></div>
          </div>

          <div className="topbar-actions">
            <div className="search-box"><Search size={17} /><input placeholder="Search workspace..." /><kbd>? K</kbd></div>
            <button className="icon-button" aria-label="Notifications"><Bell size={19} /></button>
            <div className="top-avatar">A</div>
          </div>
        </header>

        <div className="dashboard">
          <div className="page-transition" key={pageKey}>{pageRenderers[activePage]()}</div>
          <footer className="dashboard-footer">
            <span>Ã‚© 2026 TenderIQ. Intelligent Tender Analysis.</span>
            <span>Powered by FastAPI + React</span>
          </footer>
        </div>
      </main>

      <input ref={fileInputRef} type="file" accept=".pdf,.xls,.xlsx" multiple hidden />
    </div>
  );
}

export default App;








