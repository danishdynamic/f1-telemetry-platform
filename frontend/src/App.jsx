import { useEffect, useState } from "react";

import DashboardHeader from "./components/dashboard/DashboardHeader";
import StatCard from "./components/dashboard/StatCard";
import SessionSelector from "./components/dashboard/SessionSelector";

import DriverTable from "./components/drivers/DriverTable";
import SectorChart from "./components/charts/SectorChart";

import {
  getSessions,
  getGoldDriverPerformance,
  getGoldSessionSummary,
} from "./services/driverService";

function formatLapTime(seconds) {
  if (seconds == null || !Number.isFinite(seconds)) return "N/A";

  const minutes = Math.floor(seconds / 60);
  const remaining = (seconds % 60).toFixed(3);

  return `${minutes}:${remaining.padStart(6, "0")}`;
}

function App() {
  const [sessions, setSessions] = useState([]);
  const [selectedSession, setSelectedSession] = useState("");
  const [drivers, setDrivers] = useState([]);
  const [sessionSummary, setSessionSummary] = useState(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Load the available 2025 sessions when the page opens.
  useEffect(() => {
    async function loadSessions() {
      try {
        const data = await getSessions(2025);
        setSessions(data.sessions || []);
      } catch {
        setError("Unable to load sessions from the backend.");
      }
    }

    loadSessions();
  }, []);

  // Load Gold driver performance and session summary when the race changes.
  useEffect(() => {
    if (!selectedSession) {
      setDrivers([]);
      setSessionSummary(null);
      return;
    }

    async function loadSessionAnalytics() {
      setLoading(true);
      setError("");

      try {
        const [perfData, summaryData] = await Promise.all([
          getGoldDriverPerformance(selectedSession),
          getGoldSessionSummary(selectedSession),
        ]);

        const rawList = Array.isArray(perfData)
          ? perfData
          : perfData.drivers || [];

        // Map Gold schema fields to the keys expected by DriverTable and SectorChart.
        const normalizedDrivers = rawList.map((d) => ({
          ...d,
          acronym: d.acronym || `#${d.driver_number}`,
          name: d.name || d.acronym || `Driver #${d.driver_number}`,
          team: d.team || `Car #${d.driver_number}`,
          best_lap: d.best_lap ?? d.best_lap_seconds,
          average_lap: d.average_lap ?? d.average_lap_seconds,
          lap_count: d.lap_count ?? d.valid_lap_count,
        }));

        setDrivers(normalizedDrivers);

        const summary = Array.isArray(summaryData)
          ? summaryData[0] ?? null
          : summaryData ?? null;
        setSessionSummary(summary);
      } catch {
        setDrivers([]);
        setSessionSummary(null);
        setError("Unable to load Gold session analytics.");
      } finally {
        setLoading(false);
      }
    }

    loadSessionAnalytics();
  }, [selectedSession]);

  // Prefer sessionSummary values from the backend, falling back to driver list calculations.
  const driverCount = sessionSummary?.driver_count ?? drivers.length;

  const totalLaps =
    sessionSummary?.total_valid_laps ??
    drivers.reduce(
      (total, driver) =>
        total + (driver.valid_lap_count ?? driver.lap_count ?? 0),
      0
    );

  const validLapTimes = drivers
    .map((d) => d.best_lap_seconds ?? d.best_lap)
    .filter((v) => v != null);

  const fastestLapSeconds =
    sessionSummary?.fastest_lap_seconds ??
    (validLapTimes.length ? Math.min(...validLapTimes) : null);

  const avgBestLapSeconds =
    sessionSummary?.avg_best_lap_seconds ??
    (validLapTimes.length
      ? validLapTimes.reduce((sum, v) => sum + v, 0) / validLapTimes.length
      : null);

  return (
    <main className="min-h-screen bg-[#101116] px-4 py-8 text-white sm:px-8">
      <div className="mx-auto max-w-7xl space-y-8">
        <DashboardHeader />

        <div className="max-w-md">
          <SessionSelector
            sessions={sessions}
            selectedSession={selectedSession}
            onChange={setSelectedSession}
          />
        </div>

        {error && (
          <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">
            {error}
          </div>
        )}

        {!selectedSession && (
          <div className="rounded-xl border border-dashed border-white/20 p-10 text-center">
            <h2 className="text-lg font-semibold">
              Select a race session
            </h2>
            <p className="mt-2 text-sm text-gray-400">
              Choose a race above to explore driver performance.
            </p>
          </div>
        )}

        {selectedSession && (
          <>
            <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <StatCard
                title="Drivers"
                value={driverCount}
                description="Drivers with recorded lap data"
              />

              <StatCard
                title="Laps recorded"
                value={totalLaps}
                description="Valid recorded laps in Gold summary"
              />

              <StatCard
                title="Fastest lap"
                value={formatLapTime(fastestLapSeconds)}
                description="Session benchmark lap time"
              />

              <StatCard
                title="Avg best lap"
                value={formatLapTime(avgBestLapSeconds)}
                description="Mean fastest lap across all drivers"
              />
            </section>

            {loading ? (
              <p className="py-12 text-center text-gray-400">
                Loading Gold session analytics...
              </p>
            ) : (
              <>
                <DriverTable drivers={drivers} />
                <SectorChart drivers={drivers} />
              </>
            )}
          </>
        )}
      </div>
    </main>
  );
}

export default App;