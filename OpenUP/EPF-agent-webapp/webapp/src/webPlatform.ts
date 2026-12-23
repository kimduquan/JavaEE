import type {
  Platform,
  PlatformStorage,
} from '@acp-components/react';
import { createFileSystem, showDirectoryPicker, showFilePicker } from './fileSystem';

// ---------------------------------------------------------------------------
// Locale detection — browser language. Lifted into a helper so `onLocaleChanged`
// can re-read the snapshot without referencing the Platform object itself.
// ---------------------------------------------------------------------------

function detectBrowserLocale(): string | undefined {
  try {
    return typeof navigator !== 'undefined' && navigator.language
      ? navigator.language
      : undefined;
  } catch {
    return undefined;
  }
}

// ---------------------------------------------------------------------------
// localStorage-backed async storage
// ---------------------------------------------------------------------------

function createLocalStorageStorage(name: string): PlatformStorage {
  // Namespacing keeps separate logical stores (i18n, workspaces, …) isolated.
  const prefix = name ? `acp:${name}:` : 'acp:';
  return {
    getItem: async (key) => {
      try {
        return localStorage.getItem(prefix + key);
      } catch {
        return null;
      }
    },
    setItem: async (key, value) => {
      try {
        localStorage.setItem(prefix + key, value);
      } catch {
        /* storage unavailable / full */
      }
    },
    removeItem: async (key) => {
      try {
        localStorage.removeItem(prefix + key);
      } catch {
        /* noop */
      }
    },
    getItemSync: (key) => {
      try {
        return localStorage.getItem(prefix + key);
      } catch {
        return null;
      }
    },
  };
}

// ---------------------------------------------------------------------------
// Factory
// ---------------------------------------------------------------------------

export function createWebPlatform(): Platform {
  return {
    platform: 'web',
    os: undefined,
    ...({
          fs: createFileSystem(),
        }),

    dialogs: {
      openLink: (url: string) => {
        window.open(url, '_blank', 'noopener,noreferrer');
      },
      openFilePicker: async (opts?: { directory?: boolean; title?: string }) => {
        if(opts?.directory){
          return await showDirectoryPicker();
        }
        else{
          return await showFilePicker();
        }
      },
      notify: async (title: string, description?: string) => {
        // Best-effort web notification; silently no-op if disallowed.
        try {
          if (typeof Notification === 'undefined') return;
          if (Notification.permission === 'granted') {
            new Notification(title, { body: description });
          } else if (Notification.permission === 'default') {
            const perm = await Notification.requestPermission();
            if (perm === 'granted') new Notification(title, { body: description });
          }
        } catch {
          /* noop */
        }
      },
    },

    storage: (name?: string) => createLocalStorageStorage(name ?? ''),

    clipboard: {
      writeText: async (text: string) => {
        try {
          await navigator.clipboard.writeText(text);
        } catch {
          // Clipboard API unavailable / denied — silently no-op. UI surfaces
          // its own failure state; the platform contract is best-effort.
        }
      },
      readText: async () => {
        try {
          return await navigator.clipboard.readText();
        } catch {
          return '';
        }
      },
    },

    system: {
      // Web delegates to the browser language; desktop hosts read the OS
      // locale. Centralizing this here keeps `navigator` out of the UI.
      getLocale: detectBrowserLocale,
      onLocaleChanged: (handler: (locale: string | undefined) => void) => {
        const onChange = () => handler(detectBrowserLocale());
        window.addEventListener('languagechange', onChange);
        return () => window.removeEventListener('languagechange', onChange);
      },
      // restart / exportLogs — unsupported in a browser, omitted.
    },

    // openExternalEditor / updater — unsupported in a browser, omitted.
  };
}
