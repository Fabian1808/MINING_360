import { lazy, type ReactNode } from 'react';
import { BrowserRouter, Navigate, Outlet, Route, Routes, useLocation } from 'react-router-dom';
import { LoaderCircle } from 'lucide-react';
import { AuthProvider, useAuth } from './auth/AuthContext';
import { can, PERMISSIONS, type Permission } from './auth/permissions';
import { AppLayout } from './components/Layout';
import { AccessDeniedPage } from './pages/AccessDeniedPage';
import { LoginPage } from './pages/LoginPage';
import { NotFoundPage } from './pages/NotFoundPage';

const ExecutivePage = lazy(() =>
  import('./pages/ExecutivePage').then((module) => ({ default: module.ExecutivePage })),
);
const AreasPage = lazy(() =>
  import('./pages/AreasPage').then((module) => ({ default: module.AreasPage })),
);
const AreaDetailPage = lazy(() =>
  import('./pages/AreaDetailPage').then((module) => ({ default: module.AreaDetailPage })),
);
const OrganizationPage = lazy(() =>
  import('./pages/OrganizationPage').then((module) => ({ default: module.OrganizationPage })),
);
const OperationsPage = lazy(() =>
  import('./pages/OperationsPage').then((module) => ({ default: module.OperationsPage })),
);
const GerenciasPage = lazy(() =>
  import('./pages/GerenciasPage').then((module) => ({ default: module.GerenciasPage })),
);
const GerenciaPage = lazy(() =>
  import('./pages/GerenciaPage').then((module) => ({ default: module.GerenciaPage })),
);
const DigitalTwinPage = lazy(() =>
  import('./pages/DigitalTwinPage').then((module) => ({ default: module.DigitalTwinPage })),
);
const ProcessesPage = lazy(() =>
  import('./pages/ProcessesPage').then((module) => ({ default: module.ProcessesPage })),
);
const GovernancePage = lazy(() =>
  import('./pages/GovernancePage').then((module) => ({ default: module.GovernancePage })),
);
const DataCenterPage = lazy(() =>
  import('./pages/DataCenterPage').then((module) => ({ default: module.DataCenterPage })),
);
const ScenariosPage = lazy(() =>
  import('./pages/ScenariosPage').then((module) => ({ default: module.ScenariosPage })),
);
const ManagementPage = lazy(() =>
  import('./pages/ManagementPage').then((module) => ({ default: module.ManagementPage })),
);
const UsersPage = lazy(() =>
  import('./pages/UsersPage').then((module) => ({ default: module.UsersPage })),
);
const AccountPage = lazy(() =>
  import('./pages/AccountPage').then((module) => ({ default: module.AccountPage })),
);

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

function RequirePermission({ permission, children }: { permission: Permission; children: ReactNode }) {
  const { user } = useAuth();
  if (!can(user, permission)) {
    return <AccessDeniedPage />;
  }
  return <>{children}</>;
}

function page(permission: Permission, element: ReactNode) {
  return <RequirePermission permission={permission}>{element}</RequirePermission>;
}

export function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route element={<ProtectedRoute />}>
            <Route element={<AppLayout />}>
              <Route index element={page(PERMISSIONS.executiveRead, <ExecutivePage />)} />
              <Route path="areas" element={page(PERMISSIONS.areasRead, <AreasPage />)} />
              <Route path="areas/:code" element={page(PERMISSIONS.areasRead, <AreaDetailPage />)} />
              <Route path="organization" element={page(PERMISSIONS.organizationRead, <OrganizationPage />)} />
              <Route path="operations" element={page(PERMISSIONS.operationsRead, <OperationsPage />)} />
              <Route path="gerencias" element={page(PERMISSIONS.gerenciasRead, <GerenciasPage />)} />
              <Route path="gerencias/:code" element={page(PERMISSIONS.gerenciasRead, <GerenciaPage />)} />
              <Route path="digital-twin" element={page(PERMISSIONS.digitalTwinRead, <DigitalTwinPage />)} />
              <Route path="processes" element={page(PERMISSIONS.processesRead, <ProcessesPage />)} />
              <Route path="scenarios" element={page(PERMISSIONS.scenariosRead, <ScenariosPage />)} />
              <Route path="management" element={page(PERMISSIONS.managementRead, <ManagementPage />)} />
              <Route path="data-center" element={page(PERMISSIONS.governanceRead, <DataCenterPage />)} />
              <Route path="governance" element={page(PERMISSIONS.governanceRead, <GovernancePage />)} />
              <Route path="users" element={page(PERMISSIONS.usersManage, <UsersPage />)} />
              <Route path="account" element={<AccountPage />} />
              <Route path="*" element={<NotFoundPage />} />
            </Route>
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
