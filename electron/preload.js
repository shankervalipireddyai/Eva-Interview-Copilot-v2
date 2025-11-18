const { contextBridge, ipcRenderer } = require('electron');
// Use Node.js path module if available, otherwise use a fallback
let path;
try {
  path = require('path');
} catch (e) {
  // Fallback path utilities if path module is not available
  path = {
    isAbsolute: (p) => {
      // Windows: C:\ or C:/, Unix: /
      return /^([A-Z]:[\\/]|\/)/.test(p);
    },
    resolve: (p) => {
      // Simple resolve - just return the path as-is for now
      return p;
    }
  };
}

// Set up IPC listeners immediately in preload
console.log('[PRELOAD] Preload script loaded');
console.log('[PRELOAD] Setting up IPC listeners...');

// Store callbacks in closure
let onResultCallback = null;
let onErrorCallback = null;

ipcRenderer.on('action-result', (e, data) => {
  console.log('[PRELOAD] Received action-result IPC message');
  console.log('[PRELOAD] Data:', JSON.stringify(data, null, 2));
  // Forward to renderer if listener is registered
  if (onResultCallback) {
    console.log('[PRELOAD] Calling renderer callback');
    onResultCallback(data);
  } else {
    console.warn('[PRELOAD] No renderer callback registered for action-result');
  }
});

ipcRenderer.on('action-error', (e, err) => {
  console.log('[PRELOAD] Received action-error IPC message');
  console.log('[PRELOAD] Error:', JSON.stringify(err, null, 2));
  // Forward to renderer if listener is registered
  if (onErrorCallback) {
    console.log('[PRELOAD] Calling renderer error callback');
    onErrorCallback(err);
  } else {
    console.warn('[PRELOAD] No renderer callback registered for action-error');
  }
});

contextBridge.exposeInMainWorld('electronAPI', {
  onResult: (cb) => {
    console.log('[PRELOAD] onResult called - registering callback');
    onResultCallback = cb;
    console.log('[PRELOAD] Callback registered');
  },
  onError: (cb) => {
    console.log('[PRELOAD] onError called - registering callback');
    onErrorCallback = cb;
    console.log('[PRELOAD] Error callback registered');
  },
  // Helper to convert file path to file:// URL
  pathToFileUrl: (filePath) => {
    console.log(`[PRELOAD] pathToFileUrl called with: ${filePath}`);
    if (!filePath) {
      console.error('[PRELOAD] pathToFileUrl: filePath is empty');
      return '';
    }
    try {
      let normalizedPath;
      if (path.isAbsolute(filePath)) {
        console.log(`[PRELOAD] Path is absolute: ${filePath}`);
        normalizedPath = filePath.replace(/\\/g, '/');
        // For Windows paths like C:/Users/..., we need file:///C:/Users/...
        if (normalizedPath.match(/^[A-Z]:\//)) {
          // Keep the drive letter and path
          const result = `file:///${normalizedPath}`;
          console.log(`[PRELOAD] Windows drive path converted to: ${result}`);
          return result;
        }
        const result = `file:///${normalizedPath}`;
        console.log(`[PRELOAD] Absolute path converted to: ${result}`);
        return result;
      }
      normalizedPath = path.resolve(filePath).replace(/\\/g, '/');
      const result = `file:///${normalizedPath}`;
      console.log(`[PRELOAD] Relative path resolved and converted to: ${result}`);
      return result;
    } catch (e) {
      console.error('[PRELOAD] pathToFileUrl error:', e, filePath);
      // Fallback: simple replacement
      const result = `file:///${filePath.replace(/\\/g, '/')}`;
      console.log(`[PRELOAD] Fallback conversion to: ${result}`);
      return result;
    }
  }
});
