/* eslint-disable @typescript-eslint/no-explicit-any */
/**
 * AuthScreen Component
 * Handles user login and registration.
 */

import React, { useState } from 'react';
import { Leaf, ArrowRight, Loader2, User as UserIcon } from 'lucide-react';
import { useNavigate } from '@tanstack/react-router';
import type { AuthResponse } from '@/types';
import { useLogin, useRegister } from '@/hooks/use-auth';

export const AuthScreen: React.FC = () => {
  const navigate = useNavigate();
  const loginMutation = useLogin();
  const registerMutation = useRegister();
  const [userId, setUserId] = useState('');
  const [error, setError] = useState('');
  const [registeredId, setRegisteredId] = useState<string | null>(null);

  const isLoading = loginMutation.isPending || registerMutation.isPending;
  const activeError = error || loginMutation.error?.message || registerMutation.error?.message || '';

  const onLogin = (user: AuthResponse) => {
    localStorage.setItem('userId', user.user_id);
    navigate({ to: '/identify' });
  };


  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    try {
      const trimmedId = userId.trim();
      if (trimmedId.length !== 16) {
        throw new Error('User ID must be exactly 16 characters.');
      }
      const user = await loginMutation.mutateAsync({ user_id: trimmedId });
      onLogin(user);
    } catch (err: any) {
      setError(err.message || 'Login failed. Please check your User ID.');
    }
  };

  const handleRegister = async () => {
    setError('');
    try {
      const user = await registerMutation.mutateAsync();
      const newId = user.user_id.trim();
      setRegisteredId(newId);
      setUserId(newId);
      onLogin(user);
    } catch (err: any) {
      setError(err.message || 'Registration failed.');
    }
  };

  return (
    <div className="min-h-[calc(100vh-4rem)] flex items-center justify-center px-4 py-12">
      <div className="w-full max-w-md">
        
        <div className="bg-white rounded-2xl shadow-xl border border-slate-100 overflow-hidden">
          {/* Header */}
          <div className="px-8 py-8 bg-linear-to-br from-emerald-600 to-teal-700 text-center">
            <div className="w-16 h-16 bg-white/20 backdrop-blur-sm rounded-2xl flex items-center justify-center mx-auto mb-4 shadow-lg border border-white/30">
              <Leaf className="text-white" size={32} />
            </div>
            <h2 className="text-2xl font-bold text-white">Welcome Back</h2>
            <p className="text-emerald-100 mt-2 text-sm">Sign in with your Research ID</p>
          </div>

          {/* Form */}
          <div className="p-8">
            {registeredId && (
              <div className="mb-6 p-4 bg-emerald-50 border border-emerald-200 rounded-xl text-center animate-in fade-in slide-in-from-top-2">
                <p className="text-emerald-800 text-sm font-medium mb-1">Registration Successful!</p>
                <p className="text-emerald-600 text-xs">Your User ID is:</p>
                <code className="block mt-2 bg-white px-2 py-1.5 rounded border border-emerald-100 font-mono text-lg font-bold text-emerald-900 select-all">
                  {registeredId}
                </code>
                <p className="text-emerald-600 text-[10px] mt-2">Use this ID to login.</p>
              </div>
            )}

            <form onSubmit={handleLogin} className="space-y-5">
              
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5">User ID</label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                    <UserIcon className="h-5 w-5 text-slate-400" />
                  </div>
                  <input
                    type="text"
                    required
                    value={userId}
                    onChange={(e) => setUserId(e.target.value)}
                    className="block w-full pl-10 pr-3 py-2.5 border border-slate-300 rounded-xl focus:ring-emerald-500 focus:border-emerald-500 text-sm transition-shadow focus:shadow-md font-mono"
                    placeholder="16 digits Researcher ID"
                  />
                </div>
              </div>

              {activeError && (
                <div className="p-3 bg-red-50 text-red-600 text-xs rounded-lg font-medium border border-red-100">
                  {activeError}
                </div>
              )}

              <button
                type="submit"
                disabled={isLoading}
                className={`w-full flex items-center justify-center gap-2 py-3 px-4 border border-transparent rounded-xl shadow-lg text-sm font-semibold text-white transition-all
                  ${isLoading ? 'bg-emerald-500 cursor-wait' : 'bg-emerald-600 hover:bg-emerald-700 hover:shadow-emerald-500/30 transform hover:-translate-y-0.5'}`}
              >
                {isLoading ? (
                  <>
                    <Loader2 className="animate-spin h-4 w-4" /> Processing...
                  </>
                ) : (
                  <>
                    Sign In <ArrowRight className="h-4 w-4" />
                  </>
                )}
              </button>
            </form>

            <div className="mt-6 pt-6 border-t border-slate-100">
              <div className="text-center">
                 <p className="text-xs text-slate-500 mb-3">New researcher?</p>
                 <button 
                   onClick={handleRegister}
                   disabled={isLoading}
                   className="text-sm font-medium text-emerald-600 hover:text-emerald-700 hover:underline disabled:opacity-50"
                 >
                   Generate New ID
                 </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};