import { useEffect, useState } from "react";

import { analyzeResume, getApiStatus } from "../services/api";
import { createEmptyReport, getStatusLabel } from "../../../shared/utils/report";


export default function useResumeAnalysis() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [report, setReport] = useState(() => createEmptyReport());
  const [apiStatus, setApiStatus] = useState("Checking backend status...");

  useEffect(() => {
    let isMounted = true;

    async function loadApiStatus() {
      try {
        const payload = await getApiStatus();
        if (isMounted) {
          setApiStatus(payload.message || "Backend reachable");
        }
      } catch (requestError) {
        if (isMounted) {
          setApiStatus("Backend is not reachable right now.");
        }
      }
    }

    void loadApiStatus();

    return () => {
      isMounted = false;
    };
  }, []);

  async function submitAnalysis() {
    if (!selectedFile) {
      setError("Please choose a resume file before running the analysis.");
      return;
    }

    setIsSubmitting(true);
    setError("");

    try {
      const payload = await analyzeResume(selectedFile);
      setReport(payload.report);
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "The analyzer could not be reached. Please try again."
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  function updateSelectedFile(file) {
    setSelectedFile(file);

    if (file) {
      setError("");
    }
  }

  return {
    apiStatus,
    error,
    isSubmitting,
    report,
    selectedFile,
    setSelectedFile: updateSelectedFile,
    statusLabel: getStatusLabel(error, isSubmitting, report.confidence),
    submitAnalysis
  };
}
