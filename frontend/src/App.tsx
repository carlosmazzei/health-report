import { Routes, Route, Navigate } from 'react-router-dom';
import { useDashboard } from './context/DashboardContext';
import UploadPage from './pages/UploadPage';
import DashboardPage from './pages/DashboardPage';

export default function App() {
  const { state } = useDashboard();

  return (
    <Routes>
      <Route path="/upload" element={<UploadPage />} />
      <Route
        path="/dashboard"
        element={state.hasData ? <DashboardPage /> : <Navigate to="/upload" />}
      />
      <Route path="*" element={<Navigate to={state.hasData ? '/dashboard' : '/upload'} />} />
    </Routes>
  );
}
