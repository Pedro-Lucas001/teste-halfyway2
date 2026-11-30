import React, { createContext, useContext, useState, useCallback } from 'react';

const DataSyncContext = createContext(null);

export function DataSyncProvider({ children }) {
  const [versions, setVersions] = useState({
    itens: 0,
    servicos: 0,
    logs: 0,
  });

  const triggerSync = useCallback((entity = 'all') => {
    setVersions((prev) => ({
      itens: entity === 'itens' || entity === 'all' ? prev.itens + 1 : prev.itens,
      servicos: entity === 'servicos' || entity === 'all' ? prev.servicos + 1 : prev.servicos,
      logs: prev.logs + 1,
    }));
  }, []);

  return (
    <DataSyncContext.Provider value={{ versions, triggerSync }}>
      {children}
    </DataSyncContext.Provider>
  );
}

export function useDataSync() {
  const ctx = useContext(DataSyncContext);
  if (!ctx) {
    throw new Error('useDataSync deve ser utilizado dentro de um DataSyncProvider.');
  }
  return ctx;
}
