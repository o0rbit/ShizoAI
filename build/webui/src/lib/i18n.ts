// i18n helper — EN/DE dictionaries with reactive useT() hook.
// Falls back to EN if not translated.

const dict: Record<string, Record<string, string>> = {
  en: {
    // ── Common ──
    'common.refresh': '↻ refresh',
    'common.create': '+ new',
    'common.edit': 'edit',
    'common.delete': 'delete',
    'common.save': 'save',
    'common.cancel': 'cancel',
    'common.search': 'search…',
    'common.clear': '✕ clear',
    'common.loading': 'loading…',
    'common.empty': '// no data',
    'common.confirm': '⚠ confirm?',
    'common.delete_confirm': '⚠ delete?',
    'common.success': 'success',
    'common.failed': 'failed',
    'common.yes': 'yes',
    'common.no': 'no',
    'common.connected': 'connected',
    'common.disconnected': 'disconnected',
    'common.enabled': 'enabled',
    'common.disabled': 'disabled',
    'common.active': 'active',
    'common.inactive': 'inactive',
    'common.start': 'start',
    'common.stop': 'stop',
    'common.pause': 'pause',
    'common.resume': 'resume',
    'common.copy': 'copy',
    'common.export': 'export',
    'common.import': 'import',
    'common.delete_confirm_full': '⚠ delete? This cannot be undone.',
    // ── Actions ──
    'action.run': 'run',
    'action.run_kickoff': '▶ run kickoff',
    'action.edit': 'edit',
    'action.delete': '🗑',
    'action.duplicate': 'duplicate',
    'action.save': 'save',
    'action.cancel': 'cancel',
    'action.test': 'test',
    'action.connect': 'connect',
    'action.disconnect': 'disconnect',
    'action.enable': 'enable',
    'action.disable': 'disable',
    'action.activate': 'activate',
    'action.deactivate': 'deactivate',
    'action.refresh': '↻ refresh',
    'action.retry': '↻ retry',
    'action.view': 'view',
    'action.close': 'close',
    'action.toggle': 'toggle',
    // ── Status ──
    'status.running': 'running',
    'status.paused': 'pausiert',
    'status.completed': 'completed',
    'status.failed': 'failed',
    'status.pending': 'pending',
    'status.stopped': 'stopped',
    'status.idle': 'idle',
    'status.success': 'success',
    'status.error': 'error',
    'status.warning': 'warning',
    'status.info': 'info',
    // ── Page titles ──
    'page.agents': 'agents',
    'page.tasks': 'tasks',
    'page.crews': 'crews',
    'page.tools': 'tools',
    'page.templates': 'templates',
    'page.knowledge': 'knowledge',
    'page.kickoff': 'kickoff',
    'page.results': 'results',
    'page.scheduler': 'scheduler',
    'page.kanban': 'kanban',
    'page.graph': 'graph',
    'page.monitoring': 'monitoring',
    'page.settings': 'settings',
    'page.llm': 'llm providers',
    'page.env': 'env vars',
    'page.categories': 'categories',
    'page.export': 'export',
    'page.import': 'import',
    'page.users': 'users',
    'page.login': 'login',
    // ── Messages ──
    'msg.created': 'created',
    'msg.updated': 'updated',
    'msg.deleted': 'deleted',
    'msg.saved': 'saved',
    'msg.loaded': 'loaded',
    'msg.saved_toast': '✓ saved',
    'msg.deleted_toast': '✓ deleted',
    'msg.error_toast': '✗ error',
    'msg.copy_toast': '✓ copied to clipboard',
    'msg.connected_toast': '✓ connected',
    'msg.disconnected_toast': '✓ disconnected',
    'msg.enabled_toast': '✓ enabled',
    'msg.disabled_toast': '✓ disabled',
    'msg.kickoff_started': '🚀 kickoff started',
    'msg.kickoff_stopped': '⏹ kickoff stopped',
    'msg.kickoff_completed': '✓ kickoff completed',
    'msg.kickoff_failed': '✗ kickoff failed',
    'msg.duplicate_kickoff_blocked': '⚠ duplicate kickoff blocked',
    'msg.too_many_concurrent': '⚠ too many concurrent kickoffs',
    'msg.crew_inactive': '⚠ crew is inactive',
    'msg.refreshed': 'refreshed',
    'msg.exported': 'exported',
    'msg.error': 'error',
    'msg.failed_to': 'failed to',
  },
  de: {
    // ── Common ──
    'common.refresh': '↻ aktualisieren',
    'common.create': '+ neu',
    'common.edit': 'bearbeiten',
    'common.delete': 'löschen',
    'common.save': 'speichern',
    'common.cancel': 'abbrechen',
    'common.search': 'suchen…',
    'common.clear': '✕ leeren',
    'common.loading': 'lade…',
    'common.empty': '// keine Daten',
    'common.confirm': '⚠ bestätigen?',
    'common.delete_confirm': '⚠ löschen?',
    'common.success': 'erfolg',
    'common.failed': 'fehlgeschlagen',
    'common.yes': 'ja',
    'common.no': 'nein',
    'common.connected': 'verbunden',
    'common.disconnected': 'getrennt',
    'common.enabled': 'aktiviert',
    'common.disabled': 'deaktiviert',
    'common.active': 'aktiv',
    'common.inactive': 'inaktiv',
    'common.start': 'starten',
    'common.stop': 'stoppen',
    'common.pause': 'pausieren',
    'common.resume': 'fortsetzen',
    'common.copy': 'kopieren',
    'common.export': 'exportieren',
    'common.import': 'importieren',
    'common.delete_confirm_full': '⚠ unwiderruflich löschen?',
    // ── Actions ──
    'action.run': 'starten',
    'action.run_kickoff': '▶ kickoff starten',
    'action.edit': 'bearbeiten',
    'action.delete': '🗑',
    'action.duplicate': 'duplizieren',
    'action.save': 'speichern',
    'action.cancel': 'abbrechen',
    'action.test': 'testen',
    'action.connect': 'verbinden',
    'action.disconnect': 'trennen',
    'action.enable': 'aktivieren',
    'action.disable': 'deaktivieren',
    'action.activate': 'aktivieren',
    'action.deactivate': 'deaktivieren',
    'action.refresh': '↻ aktualisieren',
    'action.retry': '↻ erneut',
    'action.view': 'anzeigen',
    'action.close': 'schließen',
    'action.toggle': 'umschalten',
    // ── Status ──
    'status.running': 'läuft',
    'status.paused': 'pausiert',
    'status.completed': 'abgeschlossen',
    'status.failed': 'fehlgeschlagen',
    'status.pending': 'ausstehend',
    'status.stopped': 'gestoppt',
    'status.idle': 'inaktiv',
    'status.success': 'erfolg',
    'status.error': 'fehler',
    'status.warning': 'warnung',
    'status.info': 'info',
    // ── Page titles ──
    'page.agents': 'Agenten',
    'page.tasks': 'Aufgaben',
    'page.crews': 'Crews',
    'page.tools': 'Tools',
    'page.templates': 'Vorlagen',
    'page.knowledge': 'Wissen',
    'page.kickoff': 'Kickoff',
    'page.results': 'Ergebnisse',
    'page.scheduler': 'Zeitplan',
    'page.kanban': 'Kanban',
    'page.graph': 'Graph',
    'page.monitoring': 'Monitoring',
    'page.settings': 'Einstellungen',
    'page.llm': 'LLM-Anbieter',
    'page.env': 'Umgebungsvars',
    'page.categories': 'Kategorien',
    'page.export': 'Export',
    'page.import': 'Import',
    'page.users': 'Benutzer',
    'page.login': 'Anmeldung',
    // ── Messages ──
    'msg.created': 'erstellt',
    'msg.updated': 'aktualisiert',
    'msg.deleted': 'gelöscht',
    'msg.saved': 'gespeichert',
    'msg.loaded': 'geladen',
    'msg.saved_toast': '✓ gespeichert',
    'msg.deleted_toast': '✓ gelöscht',
    'msg.error_toast': '✗ fehler',
    'msg.copy_toast': '✓ in Zwischenablage',
    'msg.connected_toast': '✓ verbunden',
    'msg.disconnected_toast': '✓ getrennt',
    'msg.enabled_toast': '✓ aktiviert',
    'msg.disabled_toast': '✓ deaktiviert',
    'msg.kickoff_started': '🚀 kickoff gestartet',
    'msg.kickoff_stopped': '⏹ kickoff gestoppt',
    'msg.kickoff_completed': '✓ kickoff abgeschlossen',
    'msg.kickoff_failed': '✗ kickoff fehlgeschlagen',
    'msg.duplicate_kickoff_blocked': '⚠ doppelter kickoff blockiert',
    'msg.too_many_concurrent': '⚠ zu viele gleichzeitige kickoffs',
    'msg.crew_inactive': '⚠ crew ist inaktiv',
    'msg.refreshed': 'aktualisiert',
    'msg.exported': 'exportiert',
    'msg.error': 'fehler',
    'msg.failed_to': 'fehler bei',
  },
};

import * as React from 'react';

function getLang(): 'en' | 'de' {
  if (typeof window === 'undefined') return 'en';
  const stored = localStorage.getItem('shizoai.lang');
  if (stored === 'de' || stored === 'en') return stored;
  const nav = (navigator?.language || 'en').toLowerCase();
  return nav.startsWith('de') ? 'de' : 'en';
}

export function t(key: string, lang?: 'en' | 'de', fallback?: string): string {
  const l = lang || getLang();
  return dict[l]?.[key] || dict.en[key] || fallback || key;
}

export function setLang(lang: 'en' | 'de'): void {
  if (typeof window === 'undefined') return;
  localStorage.setItem('shizoai.lang', lang);
  if (typeof document !== 'undefined') document.documentElement.lang = lang;
  window.dispatchEvent(new StorageEvent('storage', { key: 'shizoai.lang', newValue: lang }));
}

export function useT(): (key: string, fallback?: string) => string {
  // Hook variant — re-renders on language change via storage event
  const [lang, setLangState] = React.useState<'en' | 'de'>(getLang());
  React.useEffect(() => {
    const handler = (e: StorageEvent) => {
      if (e.key === 'shizoai.lang' && (e.newValue === 'en' || e.newValue === 'de')) {
        setLangState(e.newValue);
        if (typeof document !== 'undefined') document.documentElement.lang = e.newValue;
      }
    };
    window.addEventListener('storage', handler);
    return () => window.removeEventListener('storage', handler);
  }, []);
  return (key: string, fallback?: string) => t(key, lang, fallback);
}