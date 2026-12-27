import { describe, expect, it } from 'vitest';
import {
  STATUS_META,
  formatCurrencyUsd,
  formatDate,
  formatDecimal,
  formatKpiValue,
  formatNumber,
  formatPercent,
  normalizeText,
  severityRank,
} from './format';

describe('formatKpiValue', () => {
  it('muestra «Sin datos» cuando no hay valor (nunca 0 ni un estimado)', () => {
    expect(formatKpiValue(null, 't/d')).toEqual({ text: 'Sin datos', unit: null });
    expect(formatKpiValue(undefined as unknown as null, 'USD')).toEqual({ text: 'Sin datos', unit: null });
    expect(formatKpiValue(Number.NaN, '%')).toEqual({ text: 'Sin datos', unit: null });
  });

  it('formatea enteros grandes sin decimales y conserva la unidad', () => {
    const value = formatKpiValue(48250, 't/d');
    expect(value.unit).toBe('t/d');
    expect(value.text).toMatch(/^48[,.\s]250$/);
  });

  it('formatea valores pequeños con hasta dos decimales', () => {
    const value = formatKpiValue(0.58, 'm³/t');
    expect(value.text.replace(',', '.')).toBe('0.58');
    expect(value.unit).toBe('m³/t');
  });

  it('formatea montos en USD como moneda', () => {
    const value = formatKpiValue(65140000, 'USD');
    expect(value.text.startsWith('US$')).toBe(true);
    expect(value.unit).toBeNull();
  });

  it('formatea porcentajes con el símbolo %', () => {
    expect(formatKpiValue(96.5, '%')).toEqual({ text: '96.5', unit: '%' });
  });
});

describe('utilidades numéricas y de fecha', () => {
  it('devuelve «No disponible» o «Sin datos» ante valores ausentes', () => {
    expect(formatNumber(null)).toBe('No disponible');
    expect(formatCurrencyUsd(undefined)).toBe('No disponible');
    expect(formatPercent(null)).toBe('No disponible');
    expect(formatDecimal(null)).toBe('Sin datos');
    expect(formatDate(null)).toBe('Sin fecha');
  });

  it('formatea fechas ISO sin desfase de zona horaria', () => {
    expect(formatDate('2026-12-27')).toMatch(/^27 dic\.? 2026$/);
    expect(formatDate('2026-12-27T06:00:00+00:00')).toMatch(/^27 dic\.? 2026$/);
    expect(formatDate('texto-invalido')).toBe('texto-invalido');
  });

  it('formatea moneda compacta', () => {
    expect(formatCurrencyUsd(65500000, true)).toMatch(/^US\$ 65[.,]5\s?M$/);
  });

  it('normaliza texto para búsquedas sin tildes ni mayúsculas', () => {
    expect(normalizeText('Exploración Geológica')).toBe('exploracion geologica');
  });
});

describe('metadatos de estado', () => {
  it('define los cuatro estados con etiquetas en español', () => {
    expect(Object.keys(STATUS_META)).toEqual(['en_plan', 'alerta', 'critico', 'sin_datos']);
    expect(STATUS_META.sin_datos.label).toBe('Sin datos');
    expect(severityRank('critico')).toBeLessThan(severityRank('alerta'));
    expect(severityRank('alerta')).toBeLessThan(severityRank('en_plan'));
  });
});
