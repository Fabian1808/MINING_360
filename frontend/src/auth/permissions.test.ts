import { describe, expect, it } from 'vitest';
import {
  can,
  canAccessPath,
  defaultPathFor,
  permissionForPath,
  PERMISSIONS,
} from './permissions';
import type { User } from '../types';

const fullPermissions = Object.values(PERMISSIONS);

function makeUser(permissions: string[]): User {
  return {
    id: 'u-1',
    email: 'test@mining360.demo',
    full_name: 'Usuario de Prueba',
    role: 'operaciones',
    role_label: 'Operaciones',
    permissions,
  };
}

describe('permisos por rol', () => {
  it('resuelve el permiso requerido para cada ruta', () => {
    expect(permissionForPath('/')).toBe('executive:read');
    expect(permissionForPath('/areas')).toBe('areas:read');
    expect(permissionForPath('/areas/PLA-PRO')).toBe('areas:read');
    expect(permissionForPath('/areas/PLA-PRO?tab=1')).toBe('areas:read');
    expect(permissionForPath('/organization')).toBe('organization:read');
    expect(permissionForPath('/organization?employee=EMP-0001')).toBe('organization:read');
    expect(permissionForPath('/operations')).toBe('operations:read');
    expect(permissionForPath('/digital-twin?installation=INST-TAJO-01')).toBe('digital_twin:read');
    expect(permissionForPath('/processes?stage=MOL')).toBe('processes:read');
    expect(permissionForPath('/governance')).toBe('governance:read');
    expect(permissionForPath('/users')).toBe('users:manage');
    expect(permissionForPath('/account')).toBeNull();
    expect(permissionForPath('/ruta-inexistente')).toBeNull();
  });

  it('evalúa capacidades y acceso a rutas para un usuario', () => {
    const operations = makeUser(['areas:read', 'digital_twin:read', 'processes:read', 'search:read']);
    expect(can(operations, 'areas:read')).toBe(true);
    expect(can(operations, 'executive:read')).toBe(false);
    expect(can(null, 'areas:read')).toBe(false);

    expect(canAccessPath(operations, '/areas')).toBe(true);
    expect(canAccessPath(makeUser(['organization:read']), '/organization')).toBe(true);
    expect(canAccessPath(operations, '/organization')).toBe(false);
    expect(canAccessPath(operations, '/digital-twin?installation=INST-PLANTA-01')).toBe(true);
    expect(canAccessPath(operations, '/processes')).toBe(true);
    expect(canAccessPath(operations, '/')).toBe(false);
    expect(canAccessPath(operations, '/governance')).toBe(false);
    expect(canAccessPath(operations, '/users')).toBe(false);
    expect(canAccessPath(operations, '/account')).toBe(true);
    // Rutas desconocidas no exigen permiso: las resuelve el layout con la página 404.
    expect(canAccessPath(operations, '/ruta-inexistente')).toBe(true);
  });

  it('elige la ruta inicial según los permisos del rol', () => {
    expect(defaultPathFor(null)).toBe('/login');
    expect(defaultPathFor(makeUser(fullPermissions))).toBe('/');
    expect(defaultPathFor(makeUser(['areas:read']))).toBe('/areas');
  });
});
