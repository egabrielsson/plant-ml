/**
 * AdminScreen Component
 * Displays system overview and model registry for admin users.
 */

import React, { useState } from 'react';
import { GitCommit, AlertTriangle, RotateCcw, TrendingDown, Award, Info, ArrowRight } from 'lucide-react';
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

  // Find the best performing model based on F1 score
  const bestModelVersionId = React.useMemo(() => {
    if (!performanceData || performanceData.length === 0) return null;
    return performanceData.reduce((best, current) => 
      current.f1Score > best.f1Score ? current : best
    ).versionId;
  }, [performanceData]);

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
  
  // Find the previous model for rollback (most recent inactive model)
  const previousModel = React.useMemo(() => {
    if (!models || models.length === 0) return null;
    const inactiveModels = models
      .filter(m => m.status === 'INACTIVE')
      .sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime());
    return inactiveModels[0] || null;
  }, [models]);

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
                const isBestModel = model.versionId === bestModelVersionId;
                const rowClassName = isBestModel 
                  ? "hover:bg-emerald-50 transition-colors bg-emerald-50/50 border-l-4 border-l-emerald-500"
                  : "hover:bg-slate-50 transition-colors";
                return (
                  <tr key={model.versionId} className={rowClassName}>
                    <td className="px-6 py-4 font-medium text-slate-900">
                      <div className="flex items-center gap-2">
                        {model.versionId}
                        {isBestModel && (
                          <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-600 text-white">
                            BEST
                          </span>
                        )}
                      </div>
                    </td>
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
      {showDeployModal && (() => {
        const deployingPerformance = performanceData?.find(p => p.versionId === showDeployModal);
        const bestPerformance = performanceData?.find(p => p.versionId === bestModelVersionId);
        const isDeployingBest = showDeployModal === bestModelVersionId;
        const isLessPerformant = deployingPerformance && bestPerformance && 
          deployingPerformance.f1Score < bestPerformance.f1Score;

        return (
          <div className="fixed inset-0 bg-gradient-to-br from-slate-900/60 via-slate-900/50 to-slate-800/60 backdrop-blur-md flex items-center justify-center z-50 p-4 animate-in fade-in duration-200">
            <div className="bg-white rounded-3xl max-w-lg w-full shadow-2xl shadow-slate-900/30 overflow-hidden animate-in zoom-in-95 duration-200">
              
              {/* Header Section with Gradient */}
              <div className={`relative px-8 pt-8 pb-6 ${isLessPerformant ? 'bg-gradient-to-br from-red-50 to-red-100/50' : 'bg-gradient-to-br from-emerald-50 to-emerald-100/50'}`}>
                <div className="flex items-start gap-4">
                  <div className={`flex-shrink-0 w-14 h-14 rounded-2xl flex items-center justify-center shadow-lg ${isLessPerformant ? 'bg-gradient-to-br from-red-500 to-red-600 shadow-red-500/30' : 'bg-gradient-to-br from-amber-500 to-amber-600 shadow-amber-500/30'}`}>
                    {isLessPerformant ? (
                      <TrendingDown className="text-white" size={28} strokeWidth={2.5} />
                    ) : (
                      <AlertTriangle className="text-white" size={28} strokeWidth={2.5} />
                    )}
                  </div>
                  <div className="flex-1">
                    <h3 className={`text-2xl font-bold mb-1 ${isLessPerformant ? 'text-red-900' : 'text-amber-900'}`}>
                      {isLessPerformant ? 'Performance Warning' : 'Confirm Deployment'}
                    </h3>
                    <p className={`text-sm ${isLessPerformant ? 'text-red-700' : 'text-amber-700'}`}>
                      Review before proceeding
                    </p>
                  </div>
                </div>
              </div>

              {/* Content Section */}
              <div className="px-8 py-6 space-y-5">
                
                {/* Deployment Info */}
                <div className="flex items-center gap-3 p-4 bg-slate-50 rounded-xl border border-slate-200">
                  <Info size={20} className="text-slate-400 flex-shrink-0" />
                  <p className="text-sm text-slate-700 leading-relaxed">
                    You are about to promote <span className="font-mono font-bold text-slate-900 bg-slate-200 px-2 py-0.5 rounded">{showDeployModal}</span> to production. 
                    This will hot-swap the active inference containers.
                  </p>
                </div>

                {/* Performance Comparison - Enhanced */}
                {isLessPerformant && deployingPerformance && bestPerformance && (
                  <div className="relative overflow-hidden rounded-2xl border-2 border-red-200 bg-gradient-to-br from-red-50 via-white to-red-50/30">
                    <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-red-500 to-red-600"></div>
                    
                    <div className="p-5 space-y-4">
                      <div className="flex items-center gap-2 mb-3">
                        <TrendingDown size={20} className="text-red-600" />
                        <h4 className="font-bold text-red-900 text-base">Lower Performance Detected</h4>
                      </div>
                      
                      {/* Visual Comparison Cards */}
                      <div className="grid grid-cols-2 gap-3">
                        {/* Selected Model */}
                        <div className="bg-white rounded-xl p-4 border border-red-200 shadow-sm">
                          <p className="text-xs font-semibold text-red-600 uppercase tracking-wide mb-2">Selected Model</p>
                          <p className="font-mono text-2xl font-bold text-red-700 mb-1">
                            {(deployingPerformance.f1Score * 100).toFixed(1)}%
                          </p>
                          <div className="w-full h-2 bg-red-100 rounded-full overflow-hidden">
                            <div 
                              className="h-full bg-gradient-to-r from-red-400 to-red-600 rounded-full transition-all duration-500"
                              style={{ width: `${deployingPerformance.f1Score * 100}%` }}
                            />
                          </div>
                        </div>

                        {/* Best Model */}
                        <div className="bg-white rounded-xl p-4 border border-emerald-200 shadow-sm">
                          <div className="flex items-center gap-1 mb-2">
                            <Award size={12} className="text-emerald-600" />
                            <p className="text-xs font-semibold text-emerald-600 uppercase tracking-wide">Best Available</p>
                          </div>
                          <p className="font-mono text-2xl font-bold text-emerald-700 mb-1">
                            {(bestPerformance.f1Score * 100).toFixed(1)}%
                          </p>
                          <div className="w-full h-2 bg-emerald-100 rounded-full overflow-hidden">
                            <div 
                              className="h-full bg-gradient-to-r from-emerald-400 to-emerald-600 rounded-full transition-all duration-500"
                              style={{ width: `${bestPerformance.f1Score * 100}%` }}
                            />
                          </div>
                        </div>
                      </div>

                      {/* Performance Loss Badge */}
                      <div className="flex items-center justify-between p-3 bg-red-100 rounded-lg">
                        <span className="text-sm font-semibold text-red-900">Performance Loss</span>
                        <span className="font-mono text-lg font-bold text-red-700 bg-white px-3 py-1 rounded-lg shadow-sm">
                          -{((bestPerformance.f1Score - deployingPerformance.f1Score) * 100).toFixed(1)}%
                        </span>
                      </div>

                      {/* Recommendation */}
                      <div className="flex items-start gap-2 p-3 bg-white rounded-lg border border-red-200">
                        <Info size={16} className="text-red-600 flex-shrink-0 mt-0.5" />
                        <p className="text-xs text-red-700 leading-relaxed">
                          Consider deploying <span className="font-mono font-semibold bg-red-100 px-1.5 py-0.5 rounded">{bestModelVersionId}</span> instead for optimal performance.
                        </p>
                      </div>
                    </div>
                  </div>
                )}

                {/* Success Message for Best Model */}
                {isDeployingBest && (
                  <div className="relative overflow-hidden rounded-2xl border-2 border-emerald-200 bg-gradient-to-br from-emerald-50 via-white to-emerald-50/30">
                    <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-emerald-500 to-emerald-600"></div>
                    <div className="p-5 flex items-center gap-4">
                      <div className="flex-shrink-0 w-12 h-12 rounded-xl bg-gradient-to-br from-emerald-500 to-emerald-600 flex items-center justify-center shadow-lg shadow-emerald-500/30">
                        <Award className="text-white" size={24} />
                      </div>
                      <div>
                        <p className="font-semibold text-emerald-900 mb-1">Optimal Choice</p>
                        <p className="text-sm text-emerald-700">
                          This is the best performing model based on F1-score.
                        </p>
                      </div>
                    </div>
                  </div>
                )}
              </div>

              {/* Action Buttons - Enhanced */}
              <div className="px-8 py-6 bg-slate-50 border-t border-slate-200 flex items-center gap-3">
                <button 
                  onClick={() => setShowDeployModal(null)}
                  disabled={isActivating}
                  className="flex-1 px-5 py-3 text-slate-700 font-semibold hover:bg-white border-2 border-slate-200 rounded-xl transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed hover:shadow-md active:scale-95"
                >
                  Cancel
                </button>
                <button 
                  onClick={() => handleDeploy(showDeployModal)}
                  disabled={isActivating}
                  className={`flex-1 px-5 py-3 font-semibold text-white rounded-xl shadow-lg transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed hover:shadow-xl active:scale-95 flex items-center justify-center gap-2 ${
                    isLessPerformant 
                      ? 'bg-gradient-to-r from-red-600 to-red-700 hover:from-red-700 hover:to-red-800 shadow-red-500/30' 
                      : 'bg-gradient-to-r from-emerald-600 to-emerald-700 hover:from-emerald-700 hover:to-emerald-800 shadow-emerald-500/30'
                  }`}
                >
                  {isActivating ? (
                    <>
                      <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
                      <span>Deploying...</span>
                    </>
                  ) : (
                    <>
                      <span>{isLessPerformant ? 'Deploy Anyway' : 'Confirm & Deploy'}</span>
                      <ArrowRight size={18} strokeWidth={2.5} />
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>
        );
      })()}

      {/* Rollback Confirmation Modal */}
      {showRollbackModal && (() => {
        const rollbackPerformance = previousModel ? performanceData?.find(p => p.versionId === previousModel.versionId) : null;
        const bestPerformance = performanceData?.find(p => p.versionId === bestModelVersionId);
        const isRollbackToBest = previousModel?.versionId === bestModelVersionId;
        const isLessPerformant = rollbackPerformance && bestPerformance && 
          rollbackPerformance.f1Score < bestPerformance.f1Score;

        return (
          <div className="fixed inset-0 bg-gradient-to-br from-slate-900/60 via-slate-900/50 to-slate-800/60 backdrop-blur-md flex items-center justify-center z-50 p-4 animate-in fade-in duration-200">
            <div className="bg-white rounded-3xl max-w-lg w-full shadow-2xl shadow-slate-900/30 overflow-hidden animate-in zoom-in-95 duration-200">
              
              {/* Header Section with Gradient */}
              <div className={`relative px-8 pt-8 pb-6 ${isLessPerformant ? 'bg-gradient-to-br from-red-50 to-red-100/50' : 'bg-gradient-to-br from-amber-50 to-amber-100/50'}`}>
                <div className="flex items-start gap-4">
                  <div className={`flex-shrink-0 w-14 h-14 rounded-2xl flex items-center justify-center shadow-lg ${isLessPerformant ? 'bg-gradient-to-br from-red-500 to-red-600 shadow-red-500/30' : 'bg-gradient-to-br from-amber-500 to-amber-600 shadow-amber-500/30'}`}>
                    {isLessPerformant ? (
                      <TrendingDown className="text-white" size={28} strokeWidth={2.5} />
                    ) : (
                      <RotateCcw className="text-white" size={28} strokeWidth={2.5} />
                    )}
                  </div>
                  <div className="flex-1">
                    <h3 className={`text-2xl font-bold mb-1 ${isLessPerformant ? 'text-red-900' : 'text-amber-900'}`}>
                      {isLessPerformant ? 'Performance Warning' : 'Confirm Rollback'}
                    </h3>
                    <p className={`text-sm ${isLessPerformant ? 'text-red-700' : 'text-amber-700'}`}>
                      {isLessPerformant ? 'Review before proceeding' : 'Revert to previous version'}
                    </p>
                  </div>
                </div>
              </div>

              {/* Content Section */}
              <div className="px-8 py-6 space-y-5">
                
                {/* Rollback Info */}
                <div className="flex items-center gap-3 p-4 bg-slate-50 rounded-xl border border-slate-200">
                  <Info size={20} className="text-slate-400 flex-shrink-0" />
                  <p className="text-sm text-slate-700 leading-relaxed">
                    {previousModel ? (
                      <>
                        You are about to rollback from <span className="font-mono font-bold text-slate-900 bg-slate-200 px-2 py-0.5 rounded">{activeModel?.versionId}</span> to <span className="font-mono font-bold text-slate-900 bg-slate-200 px-2 py-0.5 rounded">{previousModel.versionId}</span>. 
                        This will hot-swap the active inference containers.
                      </>
                    ) : (
                      <>This will revert to the previous model version. This will hot-swap the active inference containers.</>
                    )}
                  </p>
                </div>

                {/* Performance Comparison - Enhanced */}
                {isLessPerformant && rollbackPerformance && bestPerformance && (
                  <div className="relative overflow-hidden rounded-2xl border-2 border-red-200 bg-gradient-to-br from-red-50 via-white to-red-50/30">
                    <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-red-500 to-red-600"></div>
                    
                    <div className="p-5 space-y-4">
                      <div className="flex items-center gap-2 mb-3">
                        <TrendingDown size={20} className="text-red-600" />
                        <h4 className="font-bold text-red-900 text-base">Lower Performance Detected</h4>
                      </div>
                      
                      {/* Visual Comparison Cards */}
                      <div className="grid grid-cols-2 gap-3">
                        {/* Rollback Target Model */}
                        <div className="bg-white rounded-xl p-4 border border-red-200 shadow-sm">
                          <p className="text-xs font-semibold text-red-600 uppercase tracking-wide mb-2">Rollback Target</p>
                          <p className="font-mono text-2xl font-bold text-red-700 mb-1">
                            {(rollbackPerformance.f1Score * 100).toFixed(1)}%
                          </p>
                          <div className="w-full h-2 bg-red-100 rounded-full overflow-hidden">
                            <div 
                              className="h-full bg-gradient-to-r from-red-400 to-red-600 rounded-full transition-all duration-500"
                              style={{ width: `${rollbackPerformance.f1Score * 100}%` }}
                            />
                          </div>
                        </div>

                        {/* Best Model */}
                        <div className="bg-white rounded-xl p-4 border border-emerald-200 shadow-sm">
                          <div className="flex items-center gap-1 mb-2">
                            <Award size={12} className="text-emerald-600" />
                            <p className="text-xs font-semibold text-emerald-600 uppercase tracking-wide">Best Available</p>
                          </div>
                          <p className="font-mono text-2xl font-bold text-emerald-700 mb-1">
                            {(bestPerformance.f1Score * 100).toFixed(1)}%
                          </p>
                          <div className="w-full h-2 bg-emerald-100 rounded-full overflow-hidden">
                            <div 
                              className="h-full bg-gradient-to-r from-emerald-400 to-emerald-600 rounded-full transition-all duration-500"
                              style={{ width: `${bestPerformance.f1Score * 100}%` }}
                            />
                          </div>
                        </div>
                      </div>

                      {/* Performance Loss Badge */}
                      <div className="flex items-center justify-between p-3 bg-red-100 rounded-lg">
                        <span className="text-sm font-semibold text-red-900">Performance Loss</span>
                        <span className="font-mono text-lg font-bold text-red-700 bg-white px-3 py-1 rounded-lg shadow-sm">
                          -{((bestPerformance.f1Score - rollbackPerformance.f1Score) * 100).toFixed(1)}%
                        </span>
                      </div>

                      {/* Recommendation */}
                      <div className="flex items-start gap-2 p-3 bg-white rounded-lg border border-red-200">
                        <Info size={16} className="text-red-600 flex-shrink-0 mt-0.5" />
                        <p className="text-xs text-red-700 leading-relaxed">
                          Consider deploying <span className="font-mono font-semibold bg-red-100 px-1.5 py-0.5 rounded">{bestModelVersionId}</span> instead for optimal performance.
                        </p>
                      </div>
                    </div>
                  </div>
                )}

                {/* Success Message for Rolling Back to Best Model */}
                {isRollbackToBest && !isLessPerformant && (
                  <div className="relative overflow-hidden rounded-2xl border-2 border-emerald-200 bg-gradient-to-br from-emerald-50 via-white to-emerald-50/30">
                    <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-emerald-500 to-emerald-600"></div>
                    <div className="p-5 flex items-center gap-4">
                      <div className="flex-shrink-0 w-12 h-12 rounded-xl bg-gradient-to-br from-emerald-500 to-emerald-600 flex items-center justify-center shadow-lg shadow-emerald-500/30">
                        <Award className="text-white" size={24} />
                      </div>
                      <div>
                        <p className="font-semibold text-emerald-900 mb-1">Rolling Back to Best Model</p>
                        <p className="text-sm text-emerald-700">
                          This is the best performing model based on F1-score.
                        </p>
                      </div>
                    </div>
                  </div>
                )}
              </div>

              {/* Action Buttons - Enhanced */}
              <div className="px-8 py-6 bg-slate-50 border-t border-slate-200 flex items-center gap-3">
                <button 
                  onClick={() => setShowRollbackModal(false)}
                  disabled={isRollingBack}
                  className="flex-1 px-5 py-3 text-slate-700 font-semibold hover:bg-white border-2 border-slate-200 rounded-xl transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed hover:shadow-md active:scale-95"
                >
                  Cancel
                </button>
                <button 
                  onClick={handleRollback}
                  disabled={isRollingBack}
                  className={`flex-1 px-5 py-3 font-semibold text-white rounded-xl shadow-lg transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed hover:shadow-xl active:scale-95 flex items-center justify-center gap-2 ${
                    isLessPerformant 
                      ? 'bg-gradient-to-r from-red-600 to-red-700 hover:from-red-700 hover:to-red-800 shadow-red-500/30' 
                      : 'bg-gradient-to-r from-amber-600 to-amber-700 hover:from-amber-700 hover:to-amber-800 shadow-amber-500/30'
                  }`}
                >
                  {isRollingBack ? (
                    <>
                      <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
                      <span>Rolling back...</span>
                    </>
                  ) : (
                    <>
                      <span>{isLessPerformant ? 'Rollback Anyway' : 'Confirm Rollback'}</span>
                      <RotateCcw size={18} strokeWidth={2.5} />
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>
        );
      })()}
    </div>
  );
};