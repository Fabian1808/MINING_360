import { Suspense, useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';
import {
  BarChart3,
  Building2,
  ChevronDown,
  ClipboardCheck,
  Compass,
  Cpu,
  Database,
  Factory,
  FileSpreadsheet,
  Handshake,
  Landmark,
  Leaf,
  Truck,
  Wrench,

  FlaskConical,
  Gauge,
  LoaderCircle,
  Users,
  Lock,
  LogOut,
  Map,
  Menu,
  Network,
  Mountain,
  ShieldCheck,
  UserRound,
  Workflow,
  X,
} from 'lucide-react';
import { useAuth } from '../auth/AuthContext';
import { can, PERMISSIONS, type Permission } from '../auth/permissions';
import type { User } from '../types';
import { GlobalSearch } from './GlobalSearch';

const NAV_ITEMS: Array<{
  to: string;
  label: string;
  short: string;
  icon: typeof Gauge;
  end: boolean;
  permission: Permission;
}> = [
  { to: '/', label: 'Centro de Control', short: 'Ejecutivo', icon: Gauge, end: true, permission: PERMISSIONS.executiveRead },
  { to: '/areas', label: 'Inventario de Áreas', short: 'Áreas', icon: Map, end: false, permission: PERMISSIONS.areasRead },
  { to: '/organization', label: 'Organigrama', short: 'Personal', icon: Network, end: false, permission: PERMISSIONS.organizationRead },
  { to: '/operations', label: 'Datos Operativos', short: 'Operación', icon: BarChart3, end: false, permission: PERMISSIONS.operationsRead },
  { to: '/digital-twin', label: 'Gemelo Digital 3D', short: 'Mina 3D', icon: Mountain, end: false, permission: PERMISSIONS.digitalTwinRead },
  { to: '/processes', label: 'Cadena de Valor', short: 'Procesos', icon: Workflow, end: false, permission: PERMISSIONS.processesRead },
  { to: '/scenarios', label: 'Escenarios Simulados', short: 'Escenarios', icon: FlaskConical, end: false, permission: PERMISSIONS.scenariosRead },
  { to: '/management', label: 'Gestión Operativa', short: 'Gestión', icon: ClipboardCheck, end: false, permission: PERMISSIONS.managementRead },
  { to: '/data-center', label: 'Centro de Datos', short: 'Datos', icon: FileSpreadsheet, end: false, permission: PERMISSIONS.governanceRead },
  { to: '/governance', label: 'Gobierno de Datos', short: 'Gobernanza', icon: Database, end: false, permission: PERMISSIONS.governanceRead },
  { to: '/users', label: 'Usuarios', short: 'Usuarios', icon: UserRound, end: false, permission: PERMISSIONS.usersManage },
];


const GERENCIA_NAV: Array<{
  code: string;
  label: string;
  icon: typeof Gauge;
}> = [
  { code: 'GER-OPS', label: 'Operaciones', icon: Factory },
  { code: 'GER-MNT', label: 'Mantenimiento', icon: Wrench },
  { code: 'GER-LOG', label: 'Logística', icon: Truck },
  { code: 'GER-FIN', label: 'Finanzas', icon: Landmark },
  { code: 'GER-RRHH', label: 'Recursos Humanos', icon: Users },
  { code: 'GER-SSO', label: 'Seguridad y Salud', icon: ShieldCheck },
  { code: 'GER-MA', label: 'Medio Ambiente', icon: Leaf },
  { code: 'GER-TI', label: 'Tecnología', icon: Cpu },
  { code: 'GER-PRY', label: 'Proyectos e Ingeniería', icon: Compass },
  { code: 'GER-COM', label: 'Comercial', icon: Handshake },
];

function GerenciasNav({ user, onNavigate }: { user: User | null; onNavigate?: () => void }) {
  const location = useLocation();
  const isSection = location.pathname === '/gerencias' || location.pathname.startsWith('/gerencias/');
  const [open, setOpen] = useState(isSection);
  useEffect(() => {
    if (isSection) setOpen(true);
  }, [isSection]);
  if (!can(user, PERMISSIONS.gerenciasRead)) return null;
  return (
    <div className="mt-4 border-t border-ink-800 pt-4">
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        aria-expanded={open}
        className="flex w-full items-center gap-2 rounded-sm px-2 py-2 text-left text-[0.68rem] font-semibold uppercase tracking-[0.16em] text-ink-400 transition hover:text-ink-100"
      >
        <Building2 className="h-3.5 w-3.5 text-brand" aria-hidden />
        <span className="flex-1">Gerencias</span>
        <ChevronDown className={`h-3.5 w-3.5 transition-transform ${open ? 'rotate-180' : ''}`} aria-hidden />
      </button>
      {open && (
        <ul className="mt-1 space-y-0.5" aria-label="Módulos por gerencia">
          <li>
            <NavLink
              to="/gerencias"
              end
              onClick={onNavigate}
              className={({ isActive }) =>
                `block rounded-sm px-3 py-1.5 text-xs transition ${
                  isActive ? 'bg-brand/10 text-white' : 'text-ink-400 hover:bg-ink-800 hover:text-ink-100'
                }`
              }
            >
              Vista general
            </NavLink>
          </li>
          {GERENCIA_NAV.map((item) => {
            const Icon = item.icon;
            return (
              <li key={item.code}>
                <NavLink
                  to={`/gerencias/${item.code}`}
                  onClick={onNavigate}
                  className={({ isActive }) =>
                    `group flex items-center gap-2 rounded-sm border-l-2 py-1.5 pl-3 pr-2 text-xs transition ${
                      isActive
                        ? 'border-brand bg-brand/10 text-white'
                        : 'border-transparent text-ink-300 hover:border-ink-500 hover:bg-ink-800 hover:text-ink-100'
                    }`
                  }
                >
                  {({ isActive }) => (
                    <>
                      <Icon className={`h-3.5 w-3.5 shrink-0 ${isActive ? 'text-brand' : 'text-ink-400 group-hover:text-ink-200'}`} aria-hidden />
                      <span className="truncate">{item.label}</span>
                    </>
                  )}
                </NavLink>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

function visibleNavItems(user: User | null) {
  return NAV_ITEMS.filter((item) => can(user, item.permission));
}

function PageLoading() {
  return (
    <div className="flex min-h-[40vh] flex-col items-center justify-center gap-3 text-ink-300" role="status">
      <LoaderCircle className="h-6 w-6 animate-spin text-brand" aria-hidden />
      <p className="text-sm">Cargando módulo…</p>
    </div>
  );
}

export function BrandMark({ compact = false }: { compact?: boolean }) {
  return (
    <div className="flex items-center gap-2.5">
      <svg viewBox="0 0 64 64" className="h-9 w-9 shrink-0" aria-hidden>
        <rect width="64" height="64" rx="10" fill="#11161a" />
        <path d="M10 47 28 15l8 14 6-9 12 27H10Z" fill="#FF5500" />
        <path d="M28 15 36 29l-6 9-8-14 6-9Z" fill="#FFB38A" />
      </svg>
      {!compact && (
        <div className="leading-none">
          <p className="headline text-2xl tracking-wide text-white">
            MINING<span className="text-brand">360</span>
          </p>
          <p className="mt-1 text-[0.6rem] font-medium uppercase tracking-[0.18em] text-ink-400">
            Mining Intelligence Platform
          </p>
        </div>
      )}
    </div>
  );
}

function SidebarContent({ onNavigate }: { onNavigate?: () => void }) {
  const { user, logout } = useAuth();
  const navItems = visibleNavItems(user);
  return (
    <div className="flex h-full flex-col">
      <div className="flex h-16 items-center border-b border-ink-700 px-4">
        <BrandMark />
      </div>
      <nav className="flex-1 overflow-y-auto px-3 py-4" aria-label="Navegación principal">
        <p className="eyebrow mb-2 px-2">Módulos</p>
        <ul className="space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <li key={item.to}>
                <NavLink
                  to={item.to}
                  end={item.end}
                  onClick={onNavigate}
                  className={({ isActive }) =>
                    `group flex items-center gap-3 rounded-sm border-l-2 px-3 py-2.5 text-sm transition ${
                      isActive
                        ? 'border-brand bg-brand/10 text-white'
                        : 'border-transparent text-ink-300 hover:border-ink-500 hover:bg-ink-800 hover:text-ink-100'
                    }`
                  }
                >
                  {({ isActive }) => (
                    <>
                      <Icon className={`h-4 w-4 shrink-0 ${isActive ? 'text-brand' : 'text-ink-400 group-hover:text-ink-200'}`} aria-hidden />
                      <span className="font-medium">{item.label}</span>
                    </>
                  )}
                </NavLink>
              </li>
            );
          })}
        </ul>

        <GerenciasNav user={user} onNavigate={onNavigate} />

        <div className="mt-6 rounded-sm border border-ink-700 bg-ink-900/70 p-3">
          <p className="eyebrow mb-1.5 flex items-center gap-1.5">
            <ShieldCheck className="h-3.5 w-3.5 text-brand" aria-hidden />
            Modo demostración
          </p>
          <p className="text-xs leading-relaxed text-ink-300">
            MINERA ANDES 360 es una entidad <strong className="text-ink-100">sintética</strong>. Los indicadores
            son trazables y no representan a una operación real.
          </p>
        </div>
      </nav>

      <div className="border-t border-ink-700 p-3">
        <div className="flex items-center gap-3 rounded-sm bg-ink-900/70 px-3 py-2">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-sm bg-brand/15 font-display text-sm font-semibold text-brand-bright">
            {(user?.full_name ?? 'U').slice(0, 1).toUpperCase()}
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium text-ink-100">{user?.full_name ?? 'Usuario'}</p>
            <p className="truncate text-[0.68rem] uppercase tracking-wider text-ink-400">{user?.role_label}</p>
          </div>
          <Link
            to="/account"
            onClick={onNavigate}
            title="Mi cuenta y cambio de contraseña"
            aria-label="Mi cuenta y cambio de contraseña"
            className="rounded-sm p-1.5 text-ink-400 transition hover:bg-ink-700 hover:text-white"
          >
            <Lock className="h-4 w-4" aria-hidden />
          </Link>
          <button
            type="button"
            onClick={logout}
            title="Cerrar sesión"
            aria-label="Cerrar sesión"
            className="rounded-sm p-1.5 text-ink-400 transition hover:bg-ink-700 hover:text-red-400"
          >
            <LogOut className="h-4 w-4" aria-hidden />
          </button>
        </div>
      </div>
    </div>
  );
}

export function AppLayout() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();
  const { user, logout } = useAuth();
  const navItems = visibleNavItems(user);

  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    document.body.style.overflow = mobileOpen ? 'hidden' : '';
    return () => {
      document.body.style.overflow = '';
    };
  }, [mobileOpen]);

  return (
    <div className="flex min-h-screen bg-ink-950 pb-14 text-ink-100 lg:pb-0">
      <aside className="fixed inset-y-0 left-0 z-40 hidden w-64 border-r border-ink-700 bg-ink-900 lg:block">
        <SidebarContent />
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="Menú de navegación">
          <div className="absolute inset-0 bg-black/70" onClick={() => setMobileOpen(false)} aria-hidden />
          <aside className="absolute inset-y-0 left-0 w-72 border-r border-ink-700 bg-ink-900 shadow-2xl">
            <button
              type="button"
              onClick={() => setMobileOpen(false)}
              aria-label="Cerrar menú"
              className="absolute right-3 top-4 z-10 rounded-sm p-1.5 text-ink-300 hover:bg-ink-800 hover:text-white"
            >
              <X className="h-5 w-5" aria-hidden />
            </button>
            <SidebarContent onNavigate={() => setMobileOpen(false)} />
          </aside>
        </div>
      )}

      <div className="flex min-h-screen min-w-0 flex-1 flex-col lg:pl-64">
        <header className="sticky top-0 z-30 flex h-16 items-center gap-3 border-b border-ink-700 bg-ink-900/95 px-4 backdrop-blur md:px-6">
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            aria-label="Abrir menú"
            className="rounded-sm border border-ink-600 p-1.5 text-ink-200 lg:hidden"
          >
            <Menu className="h-5 w-5" aria-hidden />
          </button>
          <div className="hidden items-center gap-2 text-xs text-ink-400 sm:flex">
            <span className="inline-flex h-2 w-2 rounded-full bg-emerald-400" aria-hidden />
            <span>Plataforma operativa</span>
            <span className="text-ink-600">/</span>
            <span className="font-medium text-ink-200">Corte de datos: 27 dic 2026</span>
          </div>
          <div className="ml-auto flex flex-1 items-center justify-end gap-3 sm:flex-none">
            <div className="w-full sm:w-72 md:w-80">
              <GlobalSearch />
            </div>
            <button
              type="button"
              onClick={logout}
              className="hidden items-center gap-2 rounded-sm border border-ink-600 px-2.5 py-1.5 text-xs text-ink-300 transition hover:border-red-500/50 hover:text-red-300 md:inline-flex"
              title={`${user?.full_name ?? ''} · ${user?.email ?? ''}`}
            >
              <LogOut className="h-3.5 w-3.5" aria-hidden />
              Salir
            </button>
          </div>
        </header>

        <main className="min-w-0 flex-1 px-4 py-5 md:px-6 md:py-6">
          <Suspense fallback={<PageLoading />}>
            <Outlet />
          </Suspense>
        </main>

        <footer className="border-t border-ink-700 px-4 py-3 text-[0.68rem] text-ink-400 md:px-6">
          MINING 360 v0.2.0 · Enterprise Mining Intelligence &amp; Digital Twin Platform · Datos sintéticos de demostración
          trazables · Sin datos = «Sin datos»
        </footer>
      </div>

      {/* Barra de navegación inferior para móviles */}
      <nav
        className="fixed inset-x-0 bottom-0 z-30 grid border-t border-ink-700 bg-ink-900/95 backdrop-blur lg:hidden"
        style={{ gridTemplateColumns: `repeat(${Math.max(navItems.length, 1)}, minmax(0, 1fr))` }}
        aria-label="Navegación móvil"
      >
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                `flex flex-col items-center gap-0.5 px-1 py-2 text-[0.62rem] font-medium ${
                  isActive ? 'text-brand' : 'text-ink-400'
                }`
              }
            >
              <Icon className="h-4 w-4" aria-hidden />
              <span className="truncate">{item.short}</span>
            </NavLink>
          );
        })}
      </nav>
    </div>
  );
}
