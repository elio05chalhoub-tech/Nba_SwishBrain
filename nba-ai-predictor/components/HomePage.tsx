import React from 'react';
import { BarChart3, TrendingUp, Zap, Target, Users, Award, ArrowRight, Play, Newspaper, History } from 'lucide-react';
import { useTheme } from '../contexts/ThemeContext';
import { useAuth } from '../contexts/AuthContext';

interface HomePageProps {
  onNavigate: (page: 'predictions' | 'news' | 'history') => void;
  onOpenLogin?: (mode: 'login' | 'register') => void;
}

const HomePage: React.FC<HomePageProps> = ({ onNavigate, onOpenLogin }) => {
  const { theme } = useTheme();
  const { isAuthenticated } = useAuth();

  const features = [
    {
      icon: Zap,
      title: 'Prédictions IA',
      description: 'Analysez n\'importe quel match NBA avec notre modèle XGBoost avancé',
      color: 'from-yellow-400 to-orange-500',
      action: () => onNavigate('predictions')
    },
    {
      icon: TrendingUp,
      title: 'Statistiques en Temps Réel',
      description: 'Suivez les classements des équipes et des joueurs de la saison 2025-26',
      color: 'from-blue-400 to-cyan-500',
      action: () => onNavigate('predictions')
    },
    {
      icon: Newspaper,
      title: 'Actualités NBA',
      description: 'Restez informé des dernières nouvelles et transferts de la NBA',
      color: 'from-purple-400 to-pink-500',
      action: () => onNavigate('news')
    },
    {
      icon: History,
      title: 'Historique Personnel',
      description: 'Consultez toutes vos prédictions précédentes et suivez vos performances',
      color: 'from-green-400 to-emerald-500',
      action: () => onNavigate('history'),
      requiresAuth: true
    }
  ];

  const stats = [
    { label: 'Modèle IA', value: 'XGBoost v2.4', icon: Target },
    { label: 'Saison', value: '2025-26', icon: Award },
    { label: 'Équipes', value: '30', icon: Users },
    { label: 'Précision', value: '85%+', icon: TrendingUp }
  ];

  return (
    <div className={`min-h-screen ${theme === 'dark' ? 'bg-gray-950' : 'bg-gray-50'}`}>
      {/* Hero Section */}
      <div className={`relative overflow-hidden ${theme === 'dark' ? 'bg-gradient-to-br from-gray-900 via-gray-950 to-gray-900' : 'bg-gradient-to-br from-blue-50 via-white to-red-50'}`}>
        <div className="max-w-7xl mx-auto px-4 py-20 sm:py-24">
          <div className="text-center">
            <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full mb-6 bg-[#C8102E]/10 border border-[#C8102E]/20">
              <Zap className="w-4 h-4 text-[#C8102E]" />
              <span className={`text-sm font-semibold ${theme === 'dark' ? 'text-[#C8102E]' : 'text-[#C8102E]'}`}>
                Powered by XGBoost AI
              </span>
            </div>
            <h1 className={`text-5xl sm:text-6xl md:text-7xl font-extrabold mb-6 ${theme === 'dark' ? 'text-white' : 'text-gray-900'}`}>
              Prédictions NBA
              <br />
              <span className="bg-gradient-to-r from-[#C8102E] to-[#1D428A] bg-clip-text text-transparent">
                Intelligentes
              </span>
            </h1>
            <p className={`text-xl sm:text-2xl mb-8 max-w-3xl mx-auto ${theme === 'dark' ? 'text-gray-300' : 'text-gray-600'}`}>
              Analysez les matchs NBA avec l'intelligence artificielle. 
              Prédictions précises basées sur les statistiques, les blessures et les performances historiques.
            </p>
            <div className="flex flex-col sm:flex-row gap-4 justify-center">
              <button
                onClick={() => onNavigate('predictions')}
                className="group px-8 py-4 bg-gradient-to-r from-[#C8102E] to-[#1D428A] text-white rounded-xl font-semibold text-lg shadow-lg hover:shadow-xl transition-all duration-300 flex items-center justify-center gap-2 hover:scale-105"
              >
                <Play className="w-5 h-5" />
                Commencer une Prédiction
                <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
              </button>
              {!isAuthenticated && (
                <button
                  onClick={() => onOpenLogin?.('register')}
                  className={`px-8 py-4 rounded-xl font-semibold text-lg border-2 transition-all duration-300 flex items-center justify-center gap-2 ${
                    theme === 'dark'
                      ? 'border-gray-700 text-gray-300 hover:bg-gray-800'
                      : 'border-gray-300 text-gray-700 hover:bg-gray-100'
                  }`}
                >
                  <Users className="w-5 h-5" />
                  Créer un Compte
                </button>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Stats Section */}
      <div className={`py-12 ${theme === 'dark' ? 'bg-gray-900/50' : 'bg-white'}`}>
        <div className="max-w-7xl mx-auto px-4">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
            {stats.map((stat, index) => {
              const Icon = stat.icon;
              return (
                <div
                  key={index}
                  className={`text-center p-6 rounded-xl ${theme === 'dark' ? 'bg-gray-800/50 border border-gray-700' : 'bg-gray-50 border border-gray-200'}`}
                >
                  <Icon className={`w-8 h-8 mx-auto mb-3 ${theme === 'dark' ? 'text-[#C8102E]' : 'text-[#1D428A]'}`} />
                  <div className={`text-2xl font-bold mb-1 ${theme === 'dark' ? 'text-white' : 'text-gray-900'}`}>
                    {stat.value}
                  </div>
                  <div className={`text-sm ${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}`}>
                    {stat.label}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Features Section */}
      <div className="max-w-7xl mx-auto px-4 py-16">
        <div className="text-center mb-12">
          <h2 className={`text-4xl font-bold mb-4 ${theme === 'dark' ? 'text-white' : 'text-gray-900'}`}>
            Fonctionnalités
          </h2>
          <p className={`text-lg ${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}`}>
            Découvrez tout ce que notre plateforme peut faire pour vous
          </p>
        </div>

        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
          {features.map((feature, index) => {
            if (feature.requiresAuth && !isAuthenticated) return null;
            const Icon = feature.icon;
            return (
              <div
                key={index}
                onClick={feature.action}
                className={`group cursor-pointer p-6 rounded-xl border transition-all duration-300 hover:scale-105 hover:shadow-xl ${
                  theme === 'dark'
                    ? 'bg-gray-900 border-gray-800 hover:border-gray-700'
                    : 'bg-white border-gray-200 hover:border-gray-300'
                }`}
              >
                <div className={`w-12 h-12 rounded-lg bg-gradient-to-br ${feature.color} flex items-center justify-center mb-4 group-hover:scale-110 transition-transform`}>
                  <Icon className="w-6 h-6 text-white" />
                </div>
                <h3 className={`text-xl font-bold mb-2 ${theme === 'dark' ? 'text-white' : 'text-gray-900'}`}>
                  {feature.title}
                </h3>
                <p className={`text-sm mb-4 ${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}`}>
                  {feature.description}
                </p>
                <div className={`flex items-center gap-2 text-sm font-semibold ${theme === 'dark' ? 'text-[#C8102E]' : 'text-[#1D428A]'}`}>
                  En savoir plus
                  <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* How It Works Section */}
      <div className={`py-16 ${theme === 'dark' ? 'bg-gray-900/30' : 'bg-gray-100'}`}>
        <div className="max-w-7xl mx-auto px-4">
          <div className="text-center mb-12">
            <h2 className={`text-4xl font-bold mb-4 ${theme === 'dark' ? 'text-white' : 'text-gray-900'}`}>
              Comment ça fonctionne ?
            </h2>
            <p className={`text-lg ${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}`}>
              Trois étapes simples pour obtenir vos prédictions
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-8">
            {[
              {
                step: '1',
                title: 'Sélectionnez un Match',
                description: 'Choisissez deux équipes NBA que vous souhaitez analyser'
              },
              {
                step: '2',
                title: 'Analyse IA',
                description: 'Notre modèle XGBoost analyse les statistiques, blessures et performances historiques'
              },
              {
                step: '3',
                title: 'Obtenez la Prédiction',
                description: 'Recevez une prédiction détaillée avec scores, confiance et analyse de paris'
              }
            ].map((item, index) => (
              <div
                key={index}
                className={`text-center p-8 rounded-xl ${theme === 'dark' ? 'bg-gray-800/50 border border-gray-700' : 'bg-white border border-gray-200'}`}
              >
                <div className={`w-16 h-16 rounded-full bg-gradient-to-br from-[#C8102E] to-[#1D428A] flex items-center justify-center mx-auto mb-4 text-white text-2xl font-bold`}>
                  {item.step}
                </div>
                <h3 className={`text-xl font-bold mb-3 ${theme === 'dark' ? 'text-white' : 'text-gray-900'}`}>
                  {item.title}
                </h3>
                <p className={`${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}`}>
                  {item.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* CTA Section */}
      <div className={`py-16 ${theme === 'dark' ? 'bg-gradient-to-r from-gray-900 to-gray-800' : 'bg-gradient-to-r from-[#1D428A] to-[#C8102E]'}`}>
        <div className="max-w-4xl mx-auto px-4 text-center">
          <h2 className={`text-4xl font-bold mb-4 ${theme === 'dark' ? 'text-white' : 'text-white'}`}>
            Prêt à commencer ?
          </h2>
          <p className={`text-xl mb-8 ${theme === 'dark' ? 'text-gray-300' : 'text-gray-100'}`}>
            Créez un compte gratuitement et commencez à analyser les matchs NBA dès maintenant
          </p>
          <button
            onClick={() => onNavigate('predictions')}
            className="px-8 py-4 bg-white text-[#1D428A] rounded-xl font-semibold text-lg shadow-lg hover:shadow-xl transition-all duration-300 hover:scale-105 flex items-center gap-2 mx-auto"
          >
            <Play className="w-5 h-5" />
            Lancer une Prédiction
            <ArrowRight className="w-5 h-5" />
          </button>
        </div>
      </div>
    </div>
  );
};

export default HomePage;

