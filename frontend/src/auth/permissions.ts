import type { User } from '../types';

export type Permission =
  | 'executive:read'
  | 'areas:read'
  | 'organization:read'
  | 'operations:read'
  | 'digital_twin:read'
  | 'processes:read'
  | 'governance:read'
  | 'search:read'
  | 'gerencias:read'
  | 'etl:manage'
  | 'scenarios:read'
  | 'scenarios:write'
  | 'scenarios:approve'
  | 'management:read'
  | 'management:propose'
  | 'management:approve'
  | 'audit:read'
  | 'users:manage';

export const PERMISSIONS = {
  executiveRead: 'executive:read',
  areasRead: 'areas:read',
  organizationRead: 'organization:read',
  operationsRead: 'operations:read',
  digitalTwinRead: 'digital_twin:read',
  processesRead: 'processes:read',
  governanceRead: 'governance:read',
  searchRead: 'search:read',
  gerenciasRead: 'gerencias:read',
  etlManage: 'etl:manage',
  scenariosRead: 'scenarios:read',
  scenariosWrite: 'scenarios:write',
  scenariosApprove: 'scenarios:approve',
  managementRead: 'management:read',
  managementPropose: 'management:propose',
  managementApprove: 'management:approve',
  auditRead: 'audit:read',
  usersManage: 'users:manage',
} as const satisfies Record<string, Permission>;

const PATH_PERMISSIONS: Array<[prefix: string, permission: Permission]> = [
  ['/areas', PERMISSIONS.areasRead],
  ['/organization', PERMISSIONS.organizationRead],
  ['/operations', PERMISSIONS.operationsRead],
  ['/gerencias', PERMISSIONS.gerenciasRead],
  ['/digital-twin', PERMISSIONS.digitalTwinRead],
  ['/processes', PERMISSIONS.processesRead],
  ['/scenarios', PERMISSIONS.scenariosRead],
  ['/management', PERMISSIONS.managementRead],
  ['/data-center', PERMISSIONS.governanceRead],
  ['/governance', PERMISSIONS.governanceRead],
  ['/users', PERMISSIONS.usersManage],
];

export function can(user: User | null, permission: Permission): boolean {
  return Boolean(user?.permissions?.includes(permission));
}

export function permissionForPath(path: string): Permission | null {
  const pathname = path.split(/[?#]/, 1)[0] || '/';
  if (pathname === '/') return PERMISSIONS.executiveRead;
  const match = PATH_PERMISSIONS.find(
    ([prefix]) => pathname === prefix || pathname.startsWith(`${prefix}/`),
  );
  return match ? match[1] : null;
}

export function canAccessPath(user: User | null, path: string): boolean {
  const permission = permissionForPath(path);
  return permission ? can(user, permission) : true;
}

export function defaultPathFor(user: User | null): string {
  if (!user) return '/login';
  return can(user, PERMISSIONS.executiveRead) ? '/' : '/areas';
}
