import { useEffect, useMemo, useState } from 'react';
import { formatPreText, prettyJson } from '../utils/format';

type ScriptResultViewerProps = {
  title: string;
  result: any;
};

function buildSummary(result: any) {
  if (!result) {
    return 'No result yet.';
  }

  const lines = [
    `success: ${String(result.success ?? 'n/a')}`,
    `returncode: ${String(result.returncode ?? 'n/a')}`,
    `command: ${(result.command || []).join(' ') || 'n/a'}`,
  ];

  if (result.script_name) {
    lines.push(`script: ${result.script_name}`);
  }
  if (result.input_mode) {
    lines.push(`input_mode: ${result.input_mode}`);
  }
  if (result.runner) {
    lines.push(`runner: ${result.runner}`);
  }
  if (result.reason) {
    lines.push(`reason: ${result.reason}`);
  }
  if (Array.isArray(result.results)) {
    lines.push(`run_all_items: ${result.results.length}`);
  }

  return lines.join('\n');
}

export default function ScriptResultViewer({ title, result }: ScriptResultViewerProps) {
  const [activeTab, setActiveTab] = useState('summary');
  const [copyState, setCopyState] = useState('');

  const tabs = useMemo(() => {
    const next = [{ id: 'summary', label: 'Summary' }];
    if (result?.stdout) {
      next.push({ id: 'stdout', label: 'Stdout' });
    }
    if (result?.stderr) {
      next.push({ id: 'stderr', label: 'Stderr' });
    }
    next.push({ id: 'json', label: 'Raw JSON' });
    return next;
  }, [result]);

  useEffect(() => {
    setActiveTab(tabs[0]?.id || 'summary');
  }, [tabs]);

  function getTabText() {
    if (activeTab === 'stdout') {
      return String(result?.stdout || '');
    }
    if (activeTab === 'stderr') {
      return String(result?.stderr || '');
    }
    if (activeTab === 'json') {
      return prettyJson(result || {});
    }
    return buildSummary(result);
  }

  async function handleCopy() {
    const text = getTabText();
    try {
      await navigator.clipboard.writeText(text);
      setCopyState('Copied');
    } catch {
      setCopyState('Copy failed');
    }
    window.setTimeout(() => setCopyState(''), 1200);
  }

  return (
    <section className="result-viewer">
      <div className="result-toolbar">
        <strong>{title}</strong>
        <div className="result-actions">
          <button type="button" onClick={handleCopy}>
            Copy
          </button>
          {copyState && <span className="muted">{copyState}</span>}
        </div>
      </div>

      <div className="tab-row">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            type="button"
            className={`tab-btn ${activeTab === tab.id ? 'active' : ''}`}
            onClick={() => setActiveTab(tab.id)}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <pre dangerouslySetInnerHTML={{ __html: formatPreText(getTabText()) }} />
    </section>
  );
}


