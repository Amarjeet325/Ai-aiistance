"use client";

import { useState, useEffect, useCallback } from "react";
import { documentService } from "@/services/documentService";

export function useDocuments() {
  const [documents, setDocuments] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadStatusText, setUploadStatusText] = useState("");
  const [fastPathNotice, setFastPathNotice] = useState(null);
  const [error, setError] = useState(null);

  const fetchDocuments = useCallback(async () => {
    setIsLoading(true);
    try {
      const data = await documentService.getDocuments();
      setDocuments(data);
      setError(null);
    } catch (err) {
      console.error("Failed to fetch documents:", err);
      setError("Failed to load documents");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDocuments();
  }, [fetchDocuments]);

  const uploadFile = async (file) => {
    setIsUploading(true);
    setUploadProgress(0);
    setUploadStatusText("Computing SHA256 & uploading...");
    setFastPathNotice(null);
    setError(null);

    try {
      const res = await documentService.uploadDocument(file, (percent) => {
        setUploadProgress(percent);
        if (percent === 100) {
          setUploadStatusText("Checking Fast Path cache...");
        }
      });

      if (res.fast_path) {
        setFastPathNotice({
          filename: file.name,
          message: "⚡ Instant Fast Path: Document already processed. Using cached embeddings!"
        });
      } else {
        setUploadStatusText("Document indexing queued in background.");
      }

      await fetchDocuments();
      return res;
    } catch (err) {
      console.error("Upload failed:", err);
      const msg = err.response?.data?.message || err.message || "Failed to upload file";
      setError(msg);
      throw err;
    } finally {
      setIsUploading(false);
      setUploadProgress(0);
      setUploadStatusText("");
    }
  };

  const deleteDoc = async (id) => {
    try {
      await documentService.deleteDocument(id);
      setDocuments((prev) => prev.filter((d) => d.id !== id));
    } catch (err) {
      console.error("Failed to delete document:", err);
      setError("Failed to delete document");
    }
  };

  return {
    documents,
    isLoading,
    isUploading,
    uploadProgress,
    uploadStatusText,
    fastPathNotice,
    error,
    clearFastPathNotice: () => setFastPathNotice(null),
    fetchDocuments,
    uploadFile,
    deleteDoc
  };
}
