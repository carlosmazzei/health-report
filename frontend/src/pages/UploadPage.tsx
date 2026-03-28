import FileUpload from '../components/upload/FileUpload';
import type { Dataset } from '../types/metrics';

interface Props {
  onDatasetReady: (ds: Dataset) => void;
}

export default function UploadPage({ onDatasetReady }: Props) {
  return <FileUpload onDatasetReady={onDatasetReady} />;
}
