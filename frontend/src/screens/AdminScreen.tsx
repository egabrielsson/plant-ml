/**
 * AdminScreen Component
 * Displays system overview and model registry for admin users.
 */

import React, { useState } from 'react';
import { GitCommit, AlertTriangle, RotateCcw } from 'lucide-react';
import { useAdminModels, useActivateModel, useRollbackModel, useModelPerformance } from '@/hooks/use-admin-models';
import type { ModelStatus } from '@/types';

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
  const { data: fetchedModels, isLoading, error, refetch } = useAdminModels();
  const { data: performanceData } = useModelPerformance();
  const { mutate: activate, isPending: isActivating } = useActivateModel();
  const { mutate: rollback, isPending: isRollingBack } = useRollbackModel();
  const [showDeployModal, setShowDeployModal] = useState<string | null>(null);
  const [showRollbackModal, setShowRollbackModal] = useState(false);
  const [deployError, setDeployError] = useState<string | null>(null);

  // Use fetched models directly or fallback to empty array
  const models = fetchedModels || [];

  const handleDeploy = (versionId: string) => {
    setDeployError(null);
    activate(versionId, {
      onSuccess: () => {
        setShowDeployModal(null);
        refetch();
      },
      onError: (err) => {
        setDeployError(err instanceof Error ? err.message : 'Failed to deploy model');
      },
    });
  };

  const handleRollback = () => {
    setDeployError(null);
    rollback(undefined, {
      onSuccess: () => {
        setShowRollbackModal(false);
        refetch();
      },
      onError: (err) => {
        setDeployError(err instanceof Error ? err.message : 'Failed to rollback model');
      },
    });
  };

  const activeModel = models.find(m => m.status === 'ACTIVE');
  const canRollback = models.length > 1 && activeModel;

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      
      {/* Header */}
      <div className="flex justify-between items-end">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">System Overview</h1>
          <p className="text-slate-500 text-sm">Cluster Status: <span className="text-emerald-600 font-medium">k8s-prod-us-east-1</span></p>
        </div>
        {canRollback && (
          <button
            onClick={() => setShowRollbackModal(true)}
            disabled={isRollingBack}
            className="px-4 py-2 bg-amber-600 hover:bg-amber-700 disabled:opacity-50 disabled:cursor-not-allowed text-white rounded-lg font-medium shadow-lg shadow-amber-500/20 transition-colors flex items-center gap-2"
          >
            <RotateCcw size={16} />
            Rollback
          </button>
        )}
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
        {(error || deployError) && (
          <div className="px-6 py-3 text-sm text-red-600 bg-red-50 border-b border-red-100">
            {error?.message || deployError}
          </div>
        )}
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm text-slate-600">
            <thead className="bg-slate-50 text-xs uppercase font-semibold text-slate-500">
              <tr>
                <th className="px-6 py-3">Version</th>
                <th className="px-6 py-3">Timestamp</th>
                <th className="px-6 py-3">Accuracy</th>
                <th className="px-6 py-3">Precision</th>
                <th className="px-6 py-3">Recall</th>
                <th className="px-6 py-3">F1-Score</th>
                <th className="px-6 py-3">Status</th>
                <th className="px-6 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {models.map((model) => {
                const performance = performanceData?.find(p => p.versionId === model.versionId);
                return (
                  <tr key={model.versionId} className="hover:bg-slate-50 transition-colors">
                    <td className="px-6 py-4 font-medium text-slate-900">{model.versionId}</td>
                    <td className="px-6 py-4">
                      {new Date(model.timestamp).toLocaleString()}
                    </td>
                    <td className="px-6 py-4">
                      {performance ? (
                        <div className="flex items-center gap-2">
                          <div className="w-16 h-1.5 bg-slate-100 rounded-full overflow-hidden">
                            <div className="h-full bg-emerald-500" style={{ width: `${performance.accuracy * 100}%` }} />
                          </div>
                          <span>{(performance.accuracy * 100).toFixed(1)}%</span>
                        </div>
                      ) : '—'}
                    </td>
                    <td className="px-6 py-4">
                      {performance ? `${(performance.precision * 100).toFixed(1)}%` : '—'}
                    </td>
                    <td className="px-6 py-4">
                      {performance ? `${(performance.recall * 100).toFixed(1)}%` : '—'}
                    </td>
                    <td className="px-6 py-4">
                      {performance ? `${(performance.f1Score * 100).toFixed(1)}%` : '—'}
                    </td>
                    <td className="px-6 py-4"><StatusBadge status={model.status} /></td>
                    <td className="px-6 py-4 text-right">
                      {model.status !== 'ACTIVE' && (
                        <button 
                          onClick={() => setShowDeployModal(model.versionId)}
                          disabled={isActivating}
                          className="disabled:opacity-50 disabled:cursor-not-allowed text-emerald-600 hover:text-emerald-800 font-medium text-xs px-3 py-1 rounded border border-emerald-200 hover:bg-emerald-50 transition-colors"
                        >
                          Deploy
                        </button>
                      )}
                      {model.status === 'ACTIVE' && (
                        <span className="text-xs text-slate-400 italic">Current Production</span>
                      )}
                    </td>
                  </tr>
                );
              })}
              {(!models.length && !isLoading) && (
                <tr>
                  <td colSpan={8} className="px-6 py-6 text-center text-sm text-slate-500">
                    No models available.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
        {isLoading && (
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
                disabled={isActivating}
                className="px-4 py-2 text-slate-600 hover:bg-slate-100 rounded-lg font-medium transition-colors disabled:opacity-50"
              >
                Cancel
              </button>
              <button 
                onClick={() => handleDeploy(showDeployModal)}
                disabled={isActivating}
                className="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 disabled:cursor-not-allowed text-white rounded-lg font-medium shadow-lg shadow-emerald-500/20 transition-colors"
              >
                {isActivating ? 'Deploying...' : 'Confirm & Deploy'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Rollback Confirmation Modal */}
      {showRollbackModal && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center z-50">
          <div className="bg-white rounded-2xl p-6 max-w-md w-full shadow-2xl">
            <div className="flex items-center gap-3 text-amber-600 mb-4">
              <RotateCcw size={24} />
              <h3 className="text-lg font-bold">Confirm Rollback</h3>
            </div>
            <p className="text-slate-600 mb-6">
              This will revert to the previous model version. Are you sure?
            </p>
            <div className="flex gap-3 justify-end">
              <button 
                onClick={() => setShowRollbackModal(false)}
                disabled={isRollingBack}
                className="px-4 py-2 text-slate-600 hover:bg-slate-100 rounded-lg font-medium transition-colors disabled:opacity-50"
              >
                Cancel
              </button>
              <button 
                onClick={handleRollback}
                disabled={isRollingBack}
                className="px-4 py-2 bg-amber-600 hover:bg-amber-700 disabled:opacity-50 disabled:cursor-not-allowed text-white rounded-lg font-medium shadow-lg shadow-amber-500/20 transition-colors"
              >
                {isRollingBack ? 'Rolling back...' : 'Confirm Rollback'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};