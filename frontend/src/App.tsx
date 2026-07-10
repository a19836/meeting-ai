import { useEffect, useState } from 'react';
import { DEFAULT_BASE_URL } from './models/http';
import { useRecording } from './controllers/useRecording';
import { useMaintenance } from './controllers/useMaintenance';
import { useLiveEvents } from './controllers/useLiveEvents';
import TopBar from './views/TopBar';
import Sidebar from './views/Sidebar';
import BackendBanner from './views/BackendBanner';
import DashboardSection from './views/DashboardSection';
import RecordingSection from './views/RecordingSection';
import LanguageSection from './views/LanguageSection';
import AudioDevicesSection from './views/AudioDevicesSection';
import MaintenanceSection from './views/MaintenanceSection';
import SessionsSection from './views/SessionsSection';
import LiveEventsSection from './views/LiveEventsSection';

const VALID_PAGES = new Set(['dashboard', 'recording', 'audio', 'language', 'scripts', 'tests', 'events']);

function parseHashRoute() {
  const raw = window.location.hash.replace(/^#\/?/, '').trim().toLowerCase();
  return VALID_PAGES.has(raw) ? raw : 'dashboard';
}

export default function App() {
  const [baseUrl, setBaseUrl] = useState<string>(DEFAULT_BASE_URL);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [activePage, setActivePage] = useState<string>(parseHashRoute());
  const [sidebarVisible, setSidebarVisible] = useState(true);

  const recording = useRecording(baseUrl, setBusy, setError, setMessage);
  const maintenance = useMaintenance(baseUrl, setBusy, setError, setMessage);
  const liveEventsSessionId = recording.runningSessionId || recording.sessions[0]?.session_id || null;
  const liveEvents = useLiveEvents(baseUrl, liveEventsSessionId, activePage === 'events');

  useEffect(() => {
    function onHashChange() {
      setActivePage(parseHashRoute());
    }

    window.addEventListener('hashchange', onHashChange);
    return () => window.removeEventListener('hashchange', onHashChange);
  }, []);

  useEffect(() => {
    if (activePage === 'scripts') {
      maintenance.refreshScripts();
    }

    if (activePage === 'events') {
      recording.refreshSessionData({ silent: true });
      recording.refreshAll({ silent: true });
    }

    if (activePage === 'audio' || activePage === 'dashboard') {
      recording.refreshAll({ silent: true });
      recording.refreshAudioDevices({ silent: true });
      recording.refreshSessionData({ silent: true });
      const timer = window.setInterval(() => {
        recording.refreshAll({ silent: true });
      }, 5000);
      return () => window.clearInterval(timer);
    }
  }, [activePage]);

  function handleNavigate(pageId: string) {
    window.location.hash = `#/${pageId}`;
  }

  function handleRefresh() {
    setBusy(true);
    recording.refreshAll().finally(() => setBusy(false));
  }

  function renderPageContent() {
    if (activePage === 'dashboard') {
      return (
        <>
          <DashboardSection
            status={recording.status}
            sessionsCount={recording.sessions.length}
            transcriptCount={recording.transcriptSessions.length}
            runningSessionId={recording.runningSessionId}
          />
          <AudioDevicesSection
            audioDevices={recording.audioDevices}
            audioDevicesError={recording.audioDevicesError}
          />
          <SessionsSection
            baseUrl={baseUrl}
            sessions={recording.sessions}
            transcriptSessions={recording.transcriptSessions}
            sessionsError={recording.sessionsError}
            transcriptSessionsError={recording.transcriptSessionsError}
          />
        </>
      );
    }

    if (activePage === 'recording') {
      return (
        <>
          <RecordingSection
            status={recording.status}
            busy={busy}
            startForm={recording.startForm}
            setStartForm={recording.setStartForm}
            handleStartRecording={recording.handleStartRecording}
            stopForm={recording.stopForm}
            setStopForm={recording.setStopForm}
            handleStopRecording={recording.handleStopRecording}
            languageInput={recording.languageInput}
            setLanguageInput={recording.setLanguageInput}
            handleLanguageUpdate={recording.handleLanguageUpdate}
            showLanguageControls={false}
          />
        </>
      );
    }

    if (activePage === 'audio') {
      return (
        <AudioDevicesSection
          audioDevices={recording.audioDevices}
          audioDevicesError={recording.audioDevicesError}
        />
      );
    }

    if (activePage === 'language') {
      return (
        <LanguageSection
          busy={busy}
          status={recording.status}
          languageInput={recording.languageInput}
          setLanguageInput={recording.setLanguageInput}
          handleLanguageUpdate={recording.handleLanguageUpdate}
        />
      );
    }

    if (activePage === 'scripts') {
      return (
        <MaintenanceSection
          scripts={maintenance.scripts}
          busy={busy}
          scriptInputs={maintenance.scriptInputs}
          setScriptInputs={maintenance.setScriptInputs}
          scriptResults={maintenance.scriptResults}
          handleRunScript={maintenance.handleRunScript}
          runAllInput={maintenance.runAllInput}
          setRunAllInput={maintenance.setRunAllInput}
          runAllResult={maintenance.runAllResult}
          handleRunAll={maintenance.handleRunAll}
          testResult={maintenance.testResult}
          handleRunTests={maintenance.handleRunTests}
          showScripts={true}
          showTests={false}
        />
      );
    }

    if (activePage === 'tests') {
      return (
        <MaintenanceSection
          scripts={maintenance.scripts}
          busy={busy}
          scriptInputs={maintenance.scriptInputs}
          setScriptInputs={maintenance.setScriptInputs}
          scriptResults={maintenance.scriptResults}
          handleRunScript={maintenance.handleRunScript}
          runAllInput={maintenance.runAllInput}
          setRunAllInput={maintenance.setRunAllInput}
          runAllResult={maintenance.runAllResult}
          handleRunAll={maintenance.handleRunAll}
          testResult={maintenance.testResult}
          handleRunTests={maintenance.handleRunTests}
          showScripts={false}
          showTests={true}
        />
      );
    }

    if (activePage === 'events') {
      return (
        <LiveEventsSection
          events={liveEvents.events}
          runningSessionId={liveEventsSessionId}
          connectionStatus={liveEvents.connectionStatus}
          reconnectAttempt={liveEvents.reconnectAttempt}
        />
      );
    }

    return (
      <DashboardSection
        status={recording.status}
        sessionsCount={recording.sessions.length}
        transcriptCount={recording.transcriptSessions.length}
        runningSessionId={recording.runningSessionId}
      />
    );
  }

  return (
    <main className={`app-shell ${sidebarVisible ? '' : 'app-shell--sidebar-hidden'}`.trim()}>
      {sidebarVisible && (
        <Sidebar
          activePage={activePage}
          onNavigate={handleNavigate}
          onToggleVisibility={() => setSidebarVisible(false)}
        />
      )}

      <section className="app-main">
        {!sidebarVisible && (
          <div className="actions">
            <button type="button" onClick={() => setSidebarVisible(true)}>
              Show navigation
            </button>
          </div>
        )}
        <TopBar
          isRunning={recording.status?.is_running}
          health={recording.health}
          healthError={recording.healthError}
          statusAvailable={Boolean(recording.status) && !recording.statusError}
          baseUrl={baseUrl}
          setBaseUrl={setBaseUrl}
          busy={busy}
          onRefresh={handleRefresh}
          error={error}
          message={message}
        />

        <BackendBanner
          health={recording.health}
          healthError={recording.healthError}
          healthCheckedAt={recording.healthCheckedAt}
          statusAvailable={Boolean(recording.status) && !recording.statusError}
          statusError={recording.statusError}
          statusCheckedAt={recording.statusCheckedAt}
          sseStatus={activePage === 'events' ? liveEvents.connectionStatus : 'off-page'}
          reconnectAttempt={activePage === 'events' ? liveEvents.reconnectAttempt : 0}
          sseError={activePage === 'events' ? liveEvents.lastError : ''}
        />

        {renderPageContent()}
      </section>
    </main>
  );
}

