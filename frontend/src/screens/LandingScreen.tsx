import React from 'react';
import { Shield, LayoutDashboard, Leaf } from 'lucide-react';
import { useNavigate } from '@tanstack/react-router';

export const LandingScreen: React.FC = () => {
  const navigate = useNavigate();
  const userId = typeof window !== 'undefined' ? localStorage.getItem('userId') : null;
  const isLoggedIn = !!(userId && userId.length === 16);
  return (
    <div className="relative animate-in fade-in duration-700">
      {/* Hero Section */}
      <div className="max-w-7xl mx-auto px-6 py-12 md:py-24 flex flex-col md:flex-row items-center gap-12">
        <div className="md:w-1/2 space-y-8">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-100 border border-emerald-200 text-emerald-800 text-xs font-bold uppercase tracking-wider shadow-sm">
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
              </span>
              System Operational
          </div>
          <h1 className="text-5xl md:text-7xl font-extrabold text-slate-900 tracking-tight leading-[1.1]">
            Botany meets <br/>
            <span className="text-transparent bg-clip-text bg-linear-to-r from-emerald-600 to-teal-500">Deep Learning.</span>
          </h1>
          <p className="text-lg text-slate-600 leading-relaxed max-w-lg">
            Instant, research-grade plant identification powered by our custom ResNet50 neural network. 
            Designed for botanists, powered by data.
          </p>
          <div className="flex gap-4">
            <button 
              onClick={() => navigate({ to: isLoggedIn ? '/identify' : '/auth' })}
              className="px-8 py-4 bg-emerald-600 text-white rounded-2xl font-semibold shadow-xl shadow-emerald-500/30 hover:bg-emerald-700 transition-all transform hover:-translate-y-1 active:translate-y-0"
            >
              {isLoggedIn ? 'Start Identifying' : 'Get Started'}
            </button>
            <button 
              onClick={() => navigate({ to: isLoggedIn ? '/predictions' : '/auth' })}
              className="px-8 py-4 bg-white text-emerald-700 border border-emerald-100 rounded-2xl font-semibold hover:bg-emerald-50 hover:border-emerald-200 transition-all shadow-sm hover:shadow-md"
            >
              {isLoggedIn ? 'My Predictions' : 'Sign In'}
            </button>
          </div>
        </div>
        <div className="md:w-1/2 relative group perspective-1000">
          <div className="absolute -inset-4 bg-linear-to-r from-emerald-500 to-teal-500 rounded-full blur-3xl opacity-20 animate-pulse group-hover:opacity-30 transition-opacity"></div>
          <img 
            src="https://images.unsplash.com/photo-1542601906990-b4d3fb778b09?ixlib=rb-4.0.3&auto=format&fit=crop&w=1600&q=80" 
            alt="Monstera Leaf" 
            className="relative rounded-4xl shadow-2xl transform rotate-2 hover:rotate-0 transition-all duration-700 border-4 border-white"
          />
        </div>
      </div>
      
      {/* Features Grid */}
      <div className="bg-white py-24 border-t border-slate-100">
          <div className="max-w-7xl mx-auto px-6 grid grid-cols-1 md:grid-cols-3 gap-12">
            <div className="space-y-4 p-6 rounded-2xl bg-slate-50/50 hover:bg-slate-50 transition-colors">
                <div className="w-12 h-12 bg-white rounded-xl shadow-sm border border-slate-100 flex items-center justify-center text-emerald-600">
                  <Shield size={24} />
                </div>
                <h3 className="text-xl font-bold text-slate-900">98.4% Accuracy</h3>
                <p className="text-slate-500 leading-relaxed">State-of-the-art ResNet50 model fine-tuned on over 300,000 professionally labeled botanical images.</p>
            </div>
            <div className="space-y-4 p-6 rounded-2xl bg-slate-50/50 hover:bg-slate-50 transition-colors">
                <div className="w-12 h-12 bg-white rounded-xl shadow-sm border border-slate-100 flex items-center justify-center text-emerald-600">
                  <LayoutDashboard size={24} />
                </div>
                <h3 className="text-xl font-bold text-slate-900">Admin Control</h3>
                <p className="text-slate-500 leading-relaxed">Full lifecycle management. Rollback versions, monitor drift, and trigger retraining from the dashboard.</p>
            </div>
            <div className="space-y-4 p-6 rounded-2xl bg-slate-50/50 hover:bg-slate-50 transition-colors">
                <div className="w-12 h-12 bg-white rounded-xl shadow-sm border border-slate-100 flex items-center justify-center text-emerald-600">
                  <Leaf size={24} />
                </div>
                <h3 className="text-xl font-bold text-slate-900">Dynamic Training</h3>
                <p className="text-slate-500 leading-relaxed">The system learns. Admins can ingest new datasets and update the active model without downtime.</p>
            </div>
          </div>
      </div>
    </div>
  );
};