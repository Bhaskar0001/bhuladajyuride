'use client';

import { useCallback, useEffect, useState } from 'react';
import { formatUtcToIstTime, translations, type Locale } from '@bhuladajyu/shared/i18n';
import type { HealthResponse, PublicConfig } from '@bhuladajyu/shared/types';

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? 'http://localhost:8000';

type LoadState =
  | { status: 'loading' }
  | { status: 'error'; message: string }
  | { status: 'ready'; health: HealthResponse; config: PublicConfig };

export default function OperationsHome() {
  const [locale, setLocale] = useState<Locale>('hi');
  const [state, setState] = useState<LoadState>({ status: 'loading' });
  const t = translations[locale];

  const loadStatus = useCallback(async () => {
    setState({ status: 'loading' });
    try {
      const [healthRes, configRes] = await Promise.all([
        fetch(`${API_BASE}/healthz`, { cache: 'no-store' }),
        fetch(`${API_BASE}/v1/config/public`, { cache: 'no-store' }),
      ]);
      if (!healthRes.ok || !configRes.ok) {
        setState({ status: 'error', message: t.errors.UNKNOWN_ERROR });
        return;
      }
      const health = (await healthRes.json()) as HealthResponse;
      const config = (await configRes.json()) as PublicConfig;
      setState({ status: 'ready', health, config });
    } catch {
      setState({ status: 'error', message: t.errors.NETWORK_OFFLINE });
    }
  }, [t.errors.NETWORK_OFFLINE, t.errors.UNKNOWN_ERROR]);

  useEffect(() => {
    void loadStatus();
  }, [loadStatus]);

  return (
    <div className="portal-shell">
      <aside className="portal-sidebar">
        <div>
          <div className="brand-wordmark">{t.brand.name}</div>
          <div className="brand-tagline">{t.brand.tagline}</div>
        </div>
        <nav style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          <div className="sidebar-item sidebar-item-active">{t.web.navOverview}</div>
        </nav>
      </aside>

      <main className="portal-main">
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            gap: 12,
            flexWrap: 'wrap',
          }}
        >
          <div>
            <h1 style={{ fontSize: 22, fontWeight: 700 }}>{t.web.portalTitle}</h1>
            <p style={{ fontSize: 14, color: 'var(--color-muted-text)', marginTop: 4 }}>
              {t.web.adminSignInRequired}
            </p>
          </div>
          <button
            type="button"
            className="btn-outline"
            onClick={() => setLocale((prev) => (prev === 'hi' ? 'en' : 'hi'))}
          >
            {locale === 'hi' ? 'English' : 'हिन्दी'}
          </button>
        </div>

        <section className="card">
          {state.status === 'loading' && (
            <p style={{ fontSize: 16 }}>{t.states.checkingConnection}</p>
          )}

          {state.status === 'error' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12, alignItems: 'flex-start' }}>
              <span className="chip chip-error">{t.web.notLoadedTitle}</span>
              <p style={{ fontSize: 16 }}>{state.message}</p>
              <p style={{ fontSize: 14, color: 'var(--color-muted-text)' }}>
                {t.web.notLoadedBody}
              </p>
              <button type="button" className="btn-primary" onClick={() => void loadStatus()}>
                {t.actions.retry}
              </button>
            </div>
          )}

          {state.status === 'ready' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
                <span className="chip chip-ok">{state.health.status === 'ok' ? t.brand.tagline : t.states.connectionFailedTitle}</span>
                <span style={{ fontSize: 13, color: 'var(--color-muted-text)' }}>
                  {t.states.lastUpdated} {formatUtcToIstTime(state.health.checked_at)} IST
                </span>
              </div>

              <div className="card-snow" style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                <div style={{ fontSize: 14, fontWeight: 600 }}>{t.actions.sharedSeat}</div>
                <div style={{ fontSize: 14, color: 'var(--color-muted-text)' }}>
                  {state.config.shared_seat_enabled ? t.driver.statusOnline : t.errors.FEATURE_DISABLED}
                </div>
              </div>

              <div>
                <button type="button" className="btn-outline" onClick={() => void loadStatus()}>
                  {t.actions.refresh}
                </button>
              </div>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
