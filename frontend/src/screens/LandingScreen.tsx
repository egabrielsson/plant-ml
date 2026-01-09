/**
 * LandingScreen Component
 * The main landing page for the application.
 */
import React, { useEffect, useState } from "react";
import { Camera, Database, Leaf } from "lucide-react";
import { useNavigate } from "@tanstack/react-router";
import { getPublicStats } from "@/api/plant";

export const LandingScreen: React.FC = () => {
  const navigate = useNavigate();
  const userId = localStorage.getItem("userId");
  const isLoggedIn = !!(userId && userId.length === 16);

  const [stats, setStats] = useState({ accuracy: 0, species_count: 0 });

  useEffect(() => {
    getPublicStats().then((data) => {
      setStats({ accuracy: data.accuracy, species_count: data.species_count });
    });
  }, []);

  return (
    <div className="animate-in fade-in duration-500">
      {/* Hero Section */}
      <div className="max-w-6xl mx-auto px-6 py-16 md:py-28">
        <div className="text-center max-w-3xl mx-auto">
          <h1 className="text-4xl md:text-6xl font-bold text-slate-900 tracking-tight leading-tight mb-6">
            Identify plants from photos
          </h1>
          <p className="text-lg md:text-xl text-slate-600 mb-10 max-w-2xl mx-auto">
            Upload a photo of any plant and get instant species identification.
            Built on the PlantNet-300K dataset with over 1,000 species.
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <button
              onClick={() =>
                navigate({ to: isLoggedIn ? "/identify" : "/auth" })
              }
              className="px-8 py-4 bg-emerald-600 text-white rounded-xl font-semibold hover:bg-emerald-700 transition-colors"
            >
              {isLoggedIn ? "Identify a Plant" : "Get Started"}
            </button>
            {!isLoggedIn && (
              <button
                onClick={() => navigate({ to: "/auth" })}
                className="px-8 py-4 bg-slate-100 text-slate-700 rounded-xl font-semibold hover:bg-slate-200 transition-colors"
              >
                Sign In
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Stats Section */}
      <div className="bg-slate-50 border-y border-slate-200">
        <div className="max-w-6xl mx-auto px-6 py-12">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8 text-center">
            <div>
              <div className="text-3xl md:text-4xl font-bold text-emerald-600 mb-2">
                {stats.species_count.toLocaleString()}+
              </div>
              <div className="text-slate-600">Species in database</div>
            </div>
            <div>
              <div className="text-3xl md:text-4xl font-bold text-emerald-600 mb-2">
                {stats.accuracy > 0 ? `${stats.accuracy}%` : "—"}
              </div>
              <div className="text-slate-600">Top-1 accuracy</div>
            </div>
            <div>
              <div className="text-3xl md:text-4xl font-bold text-emerald-600 mb-2">
                300K+
              </div>
              <div className="text-slate-600">Training images</div>
            </div>
          </div>
        </div>
      </div>

      {/* Features Section */}
      <div className="max-w-6xl mx-auto px-6 py-16">
        <h2 className="text-2xl md:text-3xl font-bold text-slate-900 text-center mb-12">
          How it works
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          <div className="text-center p-6">
            <div className="w-14 h-14 bg-emerald-100 rounded-xl flex items-center justify-center mx-auto mb-4">
              <Camera className="text-emerald-600" size={28} />
            </div>
            <h3 className="text-lg font-semibold text-slate-900 mb-2">
              Upload a photo
            </h3>
            <p className="text-slate-600">
              Take a photo of a plant leaf, flower, or the whole plant. Clear,
              well-lit images work best.
            </p>
          </div>
          <div className="text-center p-6">
            <div className="w-14 h-14 bg-emerald-100 rounded-xl flex items-center justify-center mx-auto mb-4">
              <Database className="text-emerald-600" size={28} />
            </div>
            <h3 className="text-lg font-semibold text-slate-900 mb-2">
              Model analysis
            </h3>
            <p className="text-slate-600">
              Our ResNet-50 model analyzes visual features and compares against
              known species prototypes.
            </p>
          </div>
          <div className="text-center p-6">
            <div className="w-14 h-14 bg-emerald-100 rounded-xl flex items-center justify-center mx-auto mb-4">
              <Leaf className="text-emerald-600" size={28} />
            </div>
            <h3 className="text-lg font-semibold text-slate-900 mb-2">
              Get results
            </h3>
            <p className="text-slate-600">
              View the top predicted species with confidence scores. Results are
              saved to your history.
            </p>
          </div>
        </div>
      </div>

      {/* Footer */}
      <div className="border-t border-slate-200 bg-slate-50">
        <div className="max-w-6xl mx-auto px-6 py-8">
          <p className="text-center text-slate-500 text-sm">
            Built with PlantNet-300K dataset • ResNet-50 architecture •
            Data-Intensive Course Project
          </p>
        </div>
      </div>
    </div>
  );
};
