
const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "https://tenderiq-6g77.onrender.com/api/v1").replace(/\/$/, "");

function createTenderFormData(files) {
  const formData = new FormData();

  formData.append("boq_file", files.boq);
  formData.append("corrigendum_file", files.corrigendum);
  formData.append("original_tender_file", files.originalTender);

  return formData;
}

async function handleApiError(response) {
  let message = `Request failed with status ${response.status}`;

  try {
    const data = await response.json();
    message = data.detail || data.message || message;
  } catch {
    // Keep the default error message.
  }

  throw new Error(message);
}

export async function checkBackendHealth() {
  const response = await fetch(`${API_BASE_URL}/health`);

  if (!response.ok) {
    await handleApiError(response);
  }

  return response.json();
}

export async function analyzeTender(files) {
  const response = await fetch(
    `${API_BASE_URL}/documents/analyze`,
    {
      method: "POST",
      body: createTenderFormData(files),
    }
  );

  if (!response.ok) {
    await handleApiError(response);
  }

  return response.json();
}

export async function getAnalysisHistory() {
  const response = await fetch(
    `${API_BASE_URL}/documents/history`
  );

  if (!response.ok) {
    await handleApiError(response);
  }

  return response.json();
}

export async function getAnalysisById(analysisId) {
  const response = await fetch(
    `${API_BASE_URL}/documents/history/${encodeURIComponent(analysisId)}`
  );

  if (!response.ok) {
    await handleApiError(response);
  }

  return response.json();
}

export async function downloadTenderReport(files, format) {
  if (!["pdf", "json"].includes(format)) {
    throw new Error("Unsupported report format.");
  }

  const endpoint =
    format === "pdf"
      ? "export/pdf"
      : "export";

  const response = await fetch(
    `${API_BASE_URL}/documents/analyze/${endpoint}`,
    {
      method: "POST",
      body: createTenderFormData(files),
    }
  );

  if (!response.ok) {
    await handleApiError(response);
  }

  const blob = await response.blob();
  const downloadUrl = window.URL.createObjectURL(blob);
  const link = document.createElement("a");

  link.href = downloadUrl;
  link.download = `tenderiq_analysis_report.${format}`;

  document.body.appendChild(link);
  link.click();
  link.remove();

  window.URL.revokeObjectURL(downloadUrl);
}



