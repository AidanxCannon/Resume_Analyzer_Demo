import { createContext, useContext, useMemo, useState } from "react";

const AnalysisContext = createContext(undefined);

export function AnalysisProvider({ children }) {
  const [analysisData, setAnalysisData] = useState(null);

  const value = useMemo(
    () => ({
      analysisData,
      setAnalysisData,
    }),
    [analysisData]
  );

  return (
    <AnalysisContext.Provider value={value}>
      {children}
    </AnalysisContext.Provider>
  );
}

export function useAnalysis() {
  const context = useContext(AnalysisContext);
  if (!context) {
    throw new Error("useAnalysis must be used within an AnalysisProvider");
  }
  return context;
}
