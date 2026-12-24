import React, { useCallback, useEffect, useState } from 'react';
import {
  ActivityIndicator,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { colors, layout, radius, spacing } from '@bhuladajyu/shared/theme';
import { formatUtcToIstTime, translations, type Locale } from '@bhuladajyu/shared/i18n';
import type { HealthResponse, PublicConfig } from '@bhuladajyu/shared/types';

const API_BASE = process.env.EXPO_PUBLIC_API_BASE_URL ?? 'http://localhost:8000';

type ViewState =
  | { kind: 'loading' }
  | { kind: 'error'; message: string }
  | { kind: 'ready'; health: HealthResponse; config: PublicConfig };

export default function App() {
  const [locale, setLocale] = useState<Locale>('hi');
  const [state, setState] = useState<ViewState>({ kind: 'loading' });
  const t = translations[locale];

  const load = useCallback(async () => {
    setState({ kind: 'loading' });
    try {
      const [hRes, cRes] = await Promise.all([
        fetch(`${API_BASE}/healthz`),
        fetch(`${API_BASE}/v1/config/public`),
      ]);
      if (!hRes.ok || !cRes.ok) {
        setState({ kind: 'error', message: t.errors.UNKNOWN_ERROR });
        return;
      }
      const health = (await hRes.json()) as HealthResponse;
      const config = (await cRes.json()) as PublicConfig;
      setState({ kind: 'ready', health, config });
    } catch {
      setState({ kind: 'error', message: t.errors.NETWORK_OFFLINE });
    }
  }, [t.errors.NETWORK_OFFLINE, t.errors.UNKNOWN_ERROR]);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <SafeAreaView style={styles.container}>
      <StatusBar style="dark" />
      <ScrollView contentContainerStyle={styles.content}>
        <View style={styles.headerRow}>
          <View>
            <Text style={styles.wordmark}>{t.brand.name}</Text>
            <Text style={styles.tagline}>{t.brand.tagline}</Text>
          </View>
          <TouchableOpacity
            accessibilityRole="button"
            style={styles.langButton}
            onPress={() => setLocale((prev) => (prev === 'hi' ? 'en' : 'hi'))}
          >
            <Text style={styles.langButtonText}>{locale === 'hi' ? 'English' : 'हिन्दी'}</Text>
          </TouchableOpacity>
        </View>

        <Text style={styles.headline}>{t.brand.welcomeHeadline}</Text>

        {state.kind === 'loading' && (
          <View style={styles.card}>
            <ActivityIndicator color={colors.primary} />
            <Text style={styles.body}>{t.states.checkingConnection}</Text>
          </View>
        )}

        {state.kind === 'error' && (
          <View style={styles.errorCard}>
            <Text style={styles.errorTitle}>{t.states.connectionFailedTitle}</Text>
            <Text style={styles.body}>{state.message}</Text>
            <TouchableOpacity
              accessibilityRole="button"
              style={styles.primaryButton}
              onPress={() => void load()}
            >
              <Text style={styles.primaryButtonText}>{t.actions.retry}</Text>
            </TouchableOpacity>
          </View>
        )}

        {state.kind === 'ready' && (
          <View style={styles.section}>
            <View style={styles.card}>
              <Text style={styles.cardTitle}>{t.actions.rideNow}</Text>
              <Text style={styles.muted}>{t.passenger.homeSubtitle}</Text>
            </View>
            <View style={styles.card}>
              <Text style={styles.cardTitle}>{t.actions.scheduleRide}</Text>
              <Text style={styles.muted}>{t.states.emptyBookings}</Text>
            </View>
            {/* Shared Seat stays hidden when shared_seat_enabled is false (PRD launch gate) */}
            {state.config.shared_seat_enabled && (
              <View style={styles.card}>
                <Text style={styles.cardTitle}>{t.actions.sharedSeat}</Text>
              </View>
            )}
            <Text style={styles.caption}>
              {t.states.lastUpdated} {formatUtcToIstTime(state.health.checked_at)} IST
            </Text>
          </View>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  content: { padding: spacing.pageMargin, gap: spacing.gutterMd },
  headerRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  wordmark: { fontSize: 22, fontWeight: '700', color: colors.inkNavy },
  tagline: { fontSize: 13, color: colors.orangeText, fontWeight: '600' },
  headline: { fontSize: 26, fontWeight: '700', color: colors.inkNavy, lineHeight: 34 },
  section: { gap: spacing.gutterSm },
  card: {
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radius.md,
    padding: spacing.gutterMd,
    gap: spacing.gutterXs,
  },
  errorCard: {
    backgroundColor: colors.errorTint,
    borderWidth: 1,
    borderColor: colors.error,
    borderRadius: radius.md,
    padding: spacing.gutterMd,
    gap: spacing.gutterSm,
  },
  errorTitle: { fontSize: 18, fontWeight: '700', color: colors.inkNavy },
  cardTitle: { fontSize: 18, fontWeight: '600', color: colors.inkNavy },
  body: { fontSize: 16, color: colors.inkNavy, lineHeight: 24 },
  muted: { fontSize: 14, color: colors.mutedText, lineHeight: 20 },
  caption: { fontSize: 13, color: colors.mutedText, fontWeight: '500' },
  langButton: {
    minHeight: layout.minTouchTarget,
    paddingHorizontal: spacing.gutterMd,
    justifyContent: 'center',
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radius.default,
  },
  langButtonText: { fontSize: 14, fontWeight: '600', color: colors.inkNavy },
  primaryButton: {
    height: layout.primaryButtonHeight,
    backgroundColor: colors.primary,
    borderRadius: radius.default,
    alignItems: 'center',
    justifyContent: 'center',
  },
  primaryButtonText: { fontSize: 16, fontWeight: '600', color: colors.onPrimary },
});
