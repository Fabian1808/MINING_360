import { BrowserRouter, Navigate, Outlet, Route, Routes, useLocation } from 'react-router-dom';
import { LoaderCircle } from 'lucide-react';
import { AuthProvider, useAuth } from './auth/AuthContext';
import { AppLayout } from './components/Layout';
import { LoginPage } from './pages/LoginPage';
import { ExecutivePage } from './pages/ExecutivePage';
import { AreasPage } from './pages/AreasPage';
import { AreaDetailPage } from './pages/AreaDetailPage';
import { DigitalTwinPage } from './pages/DigitalTwinPage';
import { ProcessesPage } from './pages/ProcessesPage';
import { GovernancePage } from './pages/GovernancePage';
import { NotFoundPage } from './pages/NotFoundPage';

function ProtectedRoute() {
  const { user, initializing } = useAuth();
  const location = useLocation();

  if (initializing) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-ink-950 text-ink-300" role="status">
        <LoaderCircle className="h-7 w-7 animate-spin text-brand" aria-hidden />
        <p className="text-sm">Validando sesión…</p>
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace state={{ from: `${location.pathname}${location.search}` }} />;
  }
  return <Outlet />;
}

export function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route element={<ProtectedRoute />}>
            <Route element={<AppLayout />}>
              <Route index element={<ExecutivePage />} />
              <Route path="areas" element={<AreasPage />} />
              <Route path="areas/:code" element={<AreaDetailPage />} />
              <Route path="digital-twin" element={<DigitalTwinPage />} />
              <Route path="processes" element={<ProcessesPage />} />
              <Route path="governance" element={<GovernancePage />} />
              <Route path="*" element={<NotFoundPage />} />
            </Route>
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
