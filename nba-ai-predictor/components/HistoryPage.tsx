import React, { useState, useEffect } from 'react';
import { History, Calendar, Trophy, TrendingUp, AlertCircle, Clock } from 'lucide-react';
import { useTheme } from '../contexts/ThemeContext';
import { useAuth } from '../contexts/AuthContext';
import { TEAMS } from '../constants';
import { PredictionResult } from '../types';
import Standings from './Standings';
import RecentScores from './RecentScores';

interface HistoryItem extends PredictionResult {
  timestamp: string;
}

const HistoryPage: React.FC = () => {
  const { theme } = useTheme();
  const { isAuthenticated, token } = useAuth();
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchHistory = async () => {
      if (!isAuthenticated || !token) {
        setError("Vous devez être connecté pour voir votre historique");
        setLoading(false);
        return;
      }

      try {
        const response = await fetch('http://localhost:5001/api/history', {
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          }
        });

        if (response.ok) {
          const data = await response.json();
          setHistory(data.history || []);
        } else {
          const errorData = await response.json().catch(() => ({ error: response.statusText }));
          setError(errorData.error || "Erreur lors du chargement de l'historique");
          console.error("Erreur historique:", errorData);
        }
      } catch (err) {
        setError("Erreur de connexion au serveur");
        console.error("Error fetching history:", err);
      } finally {
        setLoading(false);
      }
    };

    fetchHistory();
  }, [isAuthenticated, token]);

  const formatDate = (timestamp: string) => {
    try {
      const date = new Date(timestamp);
      return date.toLocaleDateString('fr-FR', {
        day: 'numeric',
        month: 'short',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      });
    } catch {
      return timestamp;
    }
  };

  const getTeam = (abbr: string) => TEAMS.find(t => t.abbr === abbr);

  if (!isAuthenticated) {
    return (
      <div className={`min-h-screen flex items-center justify-center ${theme === 'dark' ? 'bg-gray-950' : 'bg-gray-50'}`}>
        <div className={`text-center p-8 rounded-lg ${theme === 'dark' ? 'bg-gray-900' : 'bg-white'} shadow-lg`}>
          <AlertCircle className="w-16 h-16 mx-auto mb-4 text-[#C8102E]" />
          <h2 className={`text-2xl font-bold mb-2 ${theme === 'dark' ? 'text-white' : 'text-gray-900'}`}>
            Connexion requise
          </h2>
          <p className={`${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}`}>
            Vous devez être connecté pour voir votre historique de prédictions.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className={`min-h-screen ${theme === 'dark' ? 'bg-gray-950' : 'bg-gray-50'} py-8`}>
      <div className="max-w-7xl mx-auto px-4">
        <div className="flex gap-6">
          {/* Sidebar gauche - Derniers scores */}
          <aside className="hidden lg:block flex-shrink-0 sticky top-24">
            <RecentScores />
          </aside>

          {/* Contenu principal */}
          <div className="flex-1 min-w-0">
        <div className="mb-8">
          <div className="flex items-center gap-3 mb-4">
            <History className={`w-8 h-8 ${theme === 'dark' ? 'text-[#C8102E]' : 'text-[#1D428A]'}`} />
            <h1 className={`text-4xl font-bold ${theme === 'dark' ? 'text-white' : 'text-gray-900'}`}>
              Historique des Prédictions
            </h1>
          </div>
          <p className={`text-lg ${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}`}>
            Retrouvez toutes vos analyses de matchs précédentes
          </p>
        </div>

        {loading ? (
          <div className="flex items-center justify-center py-20">
            <div className={`animate-spin rounded-full h-12 w-12 border-b-2 ${theme === 'dark' ? 'border-[#C8102E]' : 'border-[#1D428A]'}`}></div>
          </div>
        ) : error ? (
          <div className={`p-6 rounded-lg text-center ${theme === 'dark' ? 'bg-red-900/30 border border-red-500/50 text-red-300' : 'bg-red-50 border border-red-200 text-red-600'}`}>
            {error}
          </div>
        ) : history.length === 0 ? (
          <div className={`text-center py-20 ${theme === 'dark' ? 'bg-gray-900' : 'bg-white'} rounded-lg shadow-lg`}>
            <History className={`w-16 h-16 mx-auto mb-4 ${theme === 'dark' ? 'text-gray-600' : 'text-gray-400'}`} />
            <h3 className={`text-xl font-semibold mb-2 ${theme === 'dark' ? 'text-white' : 'text-gray-900'}`}>
              Aucune prédiction
            </h3>
            <p className={`${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}`}>
              Analysez un match pour voir votre historique ici
            </p>
          </div>
        ) : (
          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {history.map((item) => {
              const teamA = getTeam(item.teamA.abbr);
              const teamB = getTeam(item.teamB.abbr);
              const isTeamAWinner = item.winner === item.teamA.abbr;

              return (
                <div
                  key={item.matchId}
                  className={`rounded-lg border shadow-lg overflow-hidden transition-all hover:shadow-xl ${
                    theme === 'dark'
                      ? 'bg-gray-900 border-gray-800 hover:border-gray-700'
                      : 'bg-white border-gray-200 hover:border-gray-300'
                  }`}
                >
                  {/* Header avec date */}
                  <div className={`p-4 border-b ${theme === 'dark' ? 'border-gray-800 bg-gray-950/50' : 'border-gray-200 bg-gray-50'}`}>
                    <div className="flex items-center gap-2 text-sm">
                      <Calendar className={`w-4 h-4 ${theme === 'dark' ? 'text-gray-400' : 'text-gray-500'}`} />
                      <span className={theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}>
                        {formatDate(item.timestamp)}
                      </span>
                    </div>
                  </div>

                  {/* Match */}
                  <div className="p-6">
                    <div className="flex items-center justify-between mb-4">
                      <div className="flex items-center gap-3 flex-1">
                        {teamA?.logo && (
                          <img src={teamA.logo} alt={item.teamA.abbr} className="w-10 h-10 object-contain" />
                        )}
                        <span className={`font-semibold ${isTeamAWinner ? (theme === 'dark' ? 'text-white' : 'text-gray-900') : (theme === 'dark' ? 'text-gray-400' : 'text-gray-600')}`}>
                          {item.teamA.abbr}
                        </span>
                      </div>
                      <span className={`text-2xl font-bold ${isTeamAWinner ? 'text-[#C8102E]' : (theme === 'dark' ? 'text-gray-600' : 'text-gray-400')}`}>
                        {item.scoreA}
                      </span>
                    </div>

                    <div className="flex items-center justify-center mb-4">
                      <span className={`text-sm ${theme === 'dark' ? 'text-gray-500' : 'text-gray-400'}`}>VS</span>
                    </div>

                    <div className="flex items-center justify-between mb-4">
                      <div className="flex items-center gap-3 flex-1">
                        {teamB?.logo && (
                          <img src={teamB.logo} alt={item.teamB.abbr} className="w-10 h-10 object-contain" />
                        )}
                        <span className={`font-semibold ${!isTeamAWinner ? (theme === 'dark' ? 'text-white' : 'text-gray-900') : (theme === 'dark' ? 'text-gray-400' : 'text-gray-600')}`}>
                          {item.teamB.abbr}
                        </span>
                      </div>
                      <span className={`text-2xl font-bold ${!isTeamAWinner ? 'text-[#C8102E]' : (theme === 'dark' ? 'text-gray-600' : 'text-gray-400')}`}>
                        {item.scoreB}
                      </span>
                    </div>

                    {/* Stats */}
                    <div className={`mt-4 pt-4 border-t ${theme === 'dark' ? 'border-gray-800' : 'border-gray-200'}`}>
                      <div className="flex items-center justify-between mb-2">
                        <div className="flex items-center gap-2">
                          <Trophy className={`w-4 h-4 ${theme === 'dark' ? 'text-yellow-400' : 'text-yellow-600'}`} />
                          <span className={`text-sm font-medium ${theme === 'dark' ? 'text-gray-300' : 'text-gray-700'}`}>
                            Vainqueur: {item.winner}
                          </span>
                        </div>
                      </div>
                      <div className="flex items-center justify-between mb-2">
                        <div className="flex items-center gap-2">
                          <TrendingUp className={`w-4 h-4 ${theme === 'dark' ? 'text-green-400' : 'text-green-600'}`} />
                          <span className={`text-sm ${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}`}>
                            Confiance: {item.confidence}%
                          </span>
                        </div>
                      </div>
                      <div className="flex items-center justify-between">
                        <span className={`text-sm ${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}`}>
                          Total: {item.totalPoints} pts
                        </span>
                        <span className={`text-xs px-2 py-1 rounded ${
                          item.bettingAnalysis.riskLevel === 'Secure'
                            ? theme === 'dark' ? 'bg-green-900/30 text-green-400' : 'bg-green-100 text-green-700'
                            : item.bettingAnalysis.riskLevel === 'Risky'
                            ? theme === 'dark' ? 'bg-yellow-900/30 text-yellow-400' : 'bg-yellow-100 text-yellow-700'
                            : theme === 'dark' ? 'bg-red-900/30 text-red-400' : 'bg-red-100 text-red-700'
                        }`}>
                          {item.bettingAnalysis.riskLevel}
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
          </div>

          {/* Sidebar droite - Standings */}
          <aside className="hidden xl:block flex-shrink-0 sticky top-24">
            <Standings />
          </aside>
        </div>
      </div>
    </div>
  );
};

export default HistoryPage;

