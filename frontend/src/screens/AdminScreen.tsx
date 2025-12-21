/* eslint-disable @typescript-eslint/no-explicit-any */
/**
 * AdminScreen Component
 * Displays system overview and model registry for admin users.
 */

import React, { useEffect, useState } from 'react';
import { GitCommit, AlertTriangle } from 'lucide-react';

type ModelStatus = 'ACTIVE' | 'INACTIVE';

type ModelVersion = {
  versionId: string;
  timestamp: string;
  accuracy: number;
  topK?: number;
  status: ModelStatus;
};

const mockModels: ModelVersion[] = [
  { versionId: 'v2.2.7', timestamp: '2025-12-12T08:30:00Z', accuracy: 98.9, topK: 5, status: 'ACTIVE' },
  { versionId: 'v2.2.6', timestamp: '2025-12-10T14:12:00Z', accuracy: 98.5, topK: 5, status: 'INACTIVE' },
  { versionId: 'v2.2.5', timestamp: '2025-12-08T09:01:00Z', accuracy: 98.3, topK: 3, status: 'INACTIVE' },
];

const StatusBadge = ({ status }: { status: ModelStatus }) => {
  const colors = {
    ACTIVE: 'bg-emerald-100 text-emerald-800 border-emerald-200',
    INACTIVE: 'bg-slate-100 text-slate-700 border-slate-200',
  };
  return (
    <span className={`px-2 py-1 rounded-full text-xs font-semibold border ${colors[status]}`}>
      {status}
    </span>
  );
};

export const AdminScreen: React.FC = () => {
  const [models, setModels] = useState<ModelVersion[]>(mockModels);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showDeployModal, setShowDeployModal] = useState<string | null>(null);

  useEffect(() => {
    const fetchModels = async () => {
      setLoading(true);
      setError(null);
      try {
        const userId = localStorage.getItem('userId');
        if (!userId || userId.length !== 16) {
          throw new Error('Missing or invalid userId');
        }
        const res = await fetch(`/api/admin/models/?userId=${encodeURIComponent(userId)}`, {
          method: 'GET',
          headers: {
            'Content-Type': 'application/json',
          },
        });
        if (!res.ok) throw new Error(`Failed to load models (${res.status})`);
        const data = await res.json();
        if (Array.isArray(data) && data.length) {
          setModels(data as ModelVersion[]);
        }

      } catch (e: any) {
        setError(e.message || 'Unable to load models');
      } finally {
        setLoading(false);
      }
    };
    fetchModels();
  }, []);

  const handleDeploy = (versionId: string) => {
    setModels(prev => prev.map(m => ({
      ...m,
      status: m.versionId === versionId ? 'ACTIVE' : (m.status === 'ACTIVE' ? 'INACTIVE' : m.status)
    })));
    setShowDeployModal(null);
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      
      {/* Header */}
      <div className="flex justify-between items-end">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">System Overview</h1>
          <p className="text-slate-500 text-sm">Cluster Status: <span className="text-emerald-600 font-medium">k8s-prod-us-east-1</span></p>
        </div>
      </div>

      {/* Model Registry */}
      <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-100 flex justify-between items-center">
          <h2 className="font-semibold text-slate-800 flex items-center gap-2">
            <GitCommit size={18} className="text-slate-500"/>
            Model Registry
          </h2>
          <span className="text-xs text-slate-400 font-mono">Registry ID: 88f2-a9b1</span>
        </div>
        {error && (
          <div className="px-6 py-3 text-sm text-red-600 bg-red-50 border-b border-red-100">
            {error}
          </div>
        )}
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm text-slate-600">
            <thead className="bg-slate-50 text-xs uppercase font-semibold text-slate-500">
              <tr>
                <th className="px-6 py-3">Version</th>
                <th className="px-6 py-3">Timestamp</th>
                <th className="px-6 py-3">Accuracy</th>
                <th className="px-6 py-3">Status</th>
                <th className="px-6 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {models.map((model) => (
                <tr key={model.versionId} className="hover:bg-slate-50 transition-colors">
                  <td className="px-6 py-4 font-medium text-slate-900">{model.versionId}</td>
                  <td className="px-6 py-4">
                    {new Date(model.timestamp).toLocaleString()}
                  </td>
                  <td className="px-6 py-4">
                    <div className="flex items-center gap-2">
                      <div className="w-16 h-1.5 bg-slate-100 rounded-full overflow-hidden">
                        <div className="h-full bg-emerald-500" style={{ width: `${model.accuracy}%` }} />
                      </div>
                      <span>{model.accuracy}%</span>
                    </div>
                  </td>
                  <td className="px-6 py-4"><StatusBadge status={model.status} /></td>
                  <td className="px-6 py-4 text-right">
                    {model.status !== 'ACTIVE' && (
                      <button 
                        onClick={() => setShowDeployModal(model.versionId)}
                        className="text-emerald-600 hover:text-emerald-800 font-medium text-xs px-3 py-1 rounded border border-emerald-200 hover:bg-emerald-50 transition-colors"
                      >
                        Deploy
                      </button>
                    )}
                    {model.status === 'ACTIVE' && (
                      <span className="text-xs text-slate-400 italic">Current Production</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {loading && (
          <div className="px-6 py-4 text-center text-sm text-slate-500">
            Loading models…
          </div>
        )}
      </div>

      {/* Deploy Confirmation Modal */}
      {showDeployModal && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center z-50">
          <div className="bg-white rounded-2xl p-6 max-w-md w-full shadow-2xl">
            <div className="flex items-center gap-3 text-amber-600 mb-4">
              <AlertTriangle size={24} />
              <h3 className="text-lg font-bold">Confirm Deployment</h3>
            </div>
            <p className="text-slate-600 mb-6">
              You are about to promote <span className="font-mono font-bold text-slate-900">{showDeployModal}</span> to production. 
              This will hot-swap the active inference containers.
            </p>
            <div className="flex gap-3 justify-end">
              <button 
                onClick={() => setShowDeployModal(null)}
                className="px-4 py-2 text-slate-600 hover:bg-slate-100 rounded-lg font-medium transition-colors"
              >
                Cancel
              </button>
              <button 
                onClick={() => handleDeploy(showDeployModal)}
                className="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg font-medium shadow-lg shadow-emerald-500/20 transition-colors"
              >
                Confirm & Deploy
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};