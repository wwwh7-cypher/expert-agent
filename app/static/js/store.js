/**
 * Lightweight reactive state store with pub/sub.
 * All UI modules subscribe to state they care about and re-render on change.
 */

const Store = {
  _state: {
    sessions: [],
    currentSessionId: null,
    messages: [],
    isStreaming: false,
    streamingContent: '',
    activeToolCalls: {},   // { call_id: { tool_name, input, status, output } }
    error: null,
    loading: false,
  },

  _listeners: {},

  /** Get a value by dot-path from state */
  get(path) {
    const keys = path.split('.');
    let value = this._state;
    for (const key of keys) {
      if (value == null) return undefined;
      value = value[key];
    }
    return value;
  },

  /** Set a value by dot-path and notify listeners */
  set(path, value) {
    const keys = path.split('.');
    let target = this._state;
    for (let i = 0; i < keys.length - 1; i++) {
      if (!(keys[i] in target)) target[keys[i]] = {};
      target = target[keys[i]];
    }
    target[keys[keys.length - 1]] = value;
    this._notify(path, value);
  },

  /** Subscribe to changes on a path. Callback receives (newValue, oldValue). */
  on(path, callback) {
    if (!this._listeners[path]) this._listeners[path] = new Set();
    this._listeners[path].add(callback);
    // Return unsubscribe function
    return () => this._listeners[path]?.delete(callback);
  },

  /** Unsubscribe */
  off(path, callback) {
    this._listeners[path]?.delete(callback);
  },

  /** Notify all listeners matching a path */
  _notify(path, value) {
    for (const [listenerPath, callbacks] of Object.entries(this._listeners)) {
      if (path === listenerPath || path.startsWith(listenerPath + '.')) {
        callbacks.forEach((cb) => cb(value, path));
      }
    }
  },

  /** Reset streaming state */
  resetStream() {
    this.set('isStreaming', false);
    this.set('streamingContent', '');
    this.set('activeToolCalls', {});
    this.set('error', null);
  },
};

export default Store;
