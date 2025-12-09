import { useRef, type ChangeEvent } from "react";

/**
 * Custom hook to handle file uploads.
 * Provides a ref for the file input and a function to open the file picker.
 */
export const useFileUpload = (onFileSelect: (dataUrl: string) => void) => {
  const fileInputRef = useRef<HTMLInputElement>(null);

  const uploadFile = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onloadend = () => {
      if (typeof reader.result === "string") {
        onFileSelect(reader.result);
      }
    };
    reader.readAsDataURL(file);
    event.target.value = "";
  };

  const openFilePicker = () => {
    fileInputRef.current?.click();
  };

  return {
    fileInputRef,
    uploadFile,
    openFilePicker,
  };
};
