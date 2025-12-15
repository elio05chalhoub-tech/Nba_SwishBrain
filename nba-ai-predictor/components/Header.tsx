import React, { useState, useRef, useEffect } from 'react';
import { Activity, Menu, X, Newspaper, BarChart3, Sun, Moon, User, Shield, LogOut, ChevronDown, LogIn, Zap, TrendingUp, Circle, History, Home } from 'lucide-react';
import { useTheme } from '../contexts/ThemeContext';
import { useAuth } from '../contexts/AuthContext';
import LoginModal from './LoginModal';

interface HeaderProps {
  currentPage?: 'home' | 'news' | 'history' | 'predictions' | 'profile';
  onNavigate?: (page: 'home' | 'news' | 'history' | 'predictions' | 'profile') => void;
}

const Header: React.FC<HeaderProps> = ({ currentPage = 'home', onNavigate }) => {
  const [menuOpen, setMenuOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const [loginModalOpen, setLoginModalOpen] = useState(false);
  const [loginModalMode, setLoginModalMode] = useState<'login' | 'register'>('login');
  const userMenuRef = useRef<HTMLDivElement>(null);
  const { theme, toggleTheme } = useTheme();
  const { user, isAuthenticated, logout } = useAuth();

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (userMenuRef.current && !userMenuRef.current.contains(event.target as Node)) {
        setUserMenuOpen(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const menuItems = [
    { id: 'home', label: 'Accueil', icon: Home, page: 'home' as const },
    { id: 'predictions', label: 'Prédictions', icon: BarChart3, page: 'predictions' as const },
    { id: 'news', label: 'Actualités', icon: Newspaper, page: 'news' as const },
    ...(isAuthenticated ? [{ id: 'history', label: 'Historique', icon: History, page: 'history' as const }] : []),
  ];

  return (
    <header className="bg-[#1D428A] text-white shadow-lg sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="relative">
              {/* Fond avec gradient et ombre */}
              <div className="absolute inset-0 bg-gradient-to-br from-[#C8102E] to-[#1D428A] rounded-full blur-sm opacity-75"></div>
              <div className="relative bg-gradient-to-br from-[#C8102E] to-[#1D428A] p-3 rounded-full shadow-lg">
                {/* Basketball avec lignes caractéristiques */}
                <div className="relative w-8 h-8">
                  {/* Cercle principal (basketball) */}
                  <Circle className="w-8 h-8 text-white" strokeWidth={2.5} />
                  {/* Lignes du basketball */}
                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="w-full h-0.5 bg-white/80"></div>
                  </div>
                  <div className="absolute inset-0 flex items-center justify-center rotate-90">
                    <div className="w-full h-0.5 bg-white/80"></div>
                  </div>
                  {/* Icône AI au centre */}
                  <div className="absolute inset-0 flex items-center justify-center">
                    <Zap className="w-3.5 h-3.5 text-yellow-300" fill="currentColor" />
                  </div>
                </div>
              </div>
            </div>
            <div className="flex flex-col">
              <h1 className="text-2xl font-bold tracking-tight leading-tight">
                <span className="text-white">Swishbrain</span>
              </h1>
              <div className="flex items-center gap-1 mt-0.5">
                <TrendingUp className="w-3 h-3 text-[#C8102E]" />
                <span className="text-xs text-gray-300 font-medium">Powered by XGBoost</span>
              </div>
            </div>
          </div>
          
          {/* Desktop Menu */}
          <div className="hidden md:flex items-center gap-3">
            <nav className="flex items-center gap-1">
              {menuItems.map((item) => {
                const Icon = item.icon;
                const isActive = currentPage === item.page;
                return (
                  <button
                    key={item.id}
                    onClick={() => onNavigate?.(item.page)}
                    className={`flex items-center gap-2 px-4 py-2 rounded-lg transition-all ${
                      isActive
                        ? 'bg-[#C8102E] text-white'
                        : 'text-gray-200 hover:bg-white/10'
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                    <span className="font-medium">{item.label}</span>
                  </button>
                );
              })}
            </nav>

            {/* Season Badge */}
            <div className="text-xs font-medium bg-[#C8102E] px-3 py-1.5 rounded-full whitespace-nowrap">
              Season 2025-26
            </div>

            {/* Theme Toggle */}
            <button
              onClick={toggleTheme}
              className="p-2 rounded-lg text-gray-200 hover:bg-white/20 hover:scale-110 transition-all duration-200"
              aria-label="Toggle theme"
              title={theme === 'dark' ? 'Passer au thème clair' : 'Passer au thème sombre'}
            >
              {theme === 'dark' ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
            </button>

            {/* User Menu */}
            {isAuthenticated && user ? (
              <div className="relative" ref={userMenuRef}>
                <button
                  onClick={() => setUserMenuOpen(!userMenuOpen)}
                  className="flex items-center gap-2 px-3 py-2 rounded-lg text-gray-200 hover:bg-white/10 transition-colors"
                >
                  <div className="w-8 h-8 rounded-full bg-[#C8102E] flex items-center justify-center text-white font-semibold text-sm">
                    {user.username.charAt(0).toUpperCase()}
                  </div>
                  <span className="hidden lg:block text-sm font-medium">{user.username}</span>
                  <ChevronDown className={`w-4 h-4 transition-transform ${userMenuOpen ? 'rotate-180' : ''}`} />
                </button>

                {userMenuOpen && (
                  <div className={`absolute right-0 mt-2 w-56 rounded-lg shadow-xl border overflow-hidden z-50 ${theme === 'dark' ? 'bg-gray-800 border-gray-700' : 'bg-white border-gray-200'}`}>
                    <div className={`px-4 py-3 border-b ${theme === 'dark' ? 'border-gray-700' : 'border-gray-200'}`}>
                      <p className={`text-sm font-semibold ${theme === 'dark' ? 'text-white' : 'text-gray-900'}`}>{user.username}</p>
                      <p className={`text-xs ${theme === 'dark' ? 'text-gray-400' : 'text-gray-500'}`}>{user.email}</p>
                    </div>
                    <button 
                      onClick={() => {
                        onNavigate?.('profile');
                        setUserMenuOpen(false);
                      }}
                      className={`w-full flex items-center gap-3 px-4 py-3 text-left transition-colors ${theme === 'dark' ? 'text-gray-300 hover:bg-gray-700' : 'text-gray-700 hover:bg-gray-100'}`}
                    >
                      <User className="w-4 h-4" />
                      <span>Profil</span>
                    </button>
                    <button className={`w-full flex items-center gap-3 px-4 py-3 text-left transition-colors ${theme === 'dark' ? 'text-gray-300 hover:bg-gray-700' : 'text-gray-700 hover:bg-gray-100'}`}>
                      <Shield className="w-4 h-4" />
                      <span>Confidentialité</span>
                    </button>
                    <div className={`border-t ${theme === 'dark' ? 'border-gray-700' : 'border-gray-200'}`}></div>
                    <button
                      onClick={() => {
                        logout();
                        setUserMenuOpen(false);
                      }}
                      className={`w-full flex items-center gap-3 px-4 py-3 text-left transition-colors ${theme === 'dark' ? 'text-red-400 hover:bg-red-900/20' : 'text-red-600 hover:bg-red-50'}`}
                    >
                      <LogOut className="w-4 h-4" />
                      <span>Déconnexion</span>
                    </button>
                  </div>
                )}
              </div>
            ) : (
              <button
                onClick={() => {
                  setLoginModalMode('login');
                  setLoginModalOpen(true);
                }}
                className="flex items-center gap-2 px-4 py-2 rounded-lg text-gray-200 hover:bg-white/10 transition-colors"
              >
                <LogIn className="w-5 h-5" />
                <span className="hidden lg:block">Connexion</span>
              </button>
            )}
          </div>

          {/* Mobile Menu Button & Theme Toggle */}
          <div className="md:hidden flex items-center gap-2">
            <button
              onClick={toggleTheme}
              className="p-2 hover:bg-white/20 hover:scale-110 rounded-lg transition-all duration-200"
              aria-label="Toggle theme"
              title={theme === 'dark' ? 'Passer au thème clair' : 'Passer au thème sombre'}
            >
              {theme === 'dark' ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
            </button>
            <button
              onClick={() => setMenuOpen(!menuOpen)}
              className="p-2 hover:bg-white/10 rounded-lg transition-colors"
              aria-label="Toggle menu"
            >
              {menuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
            </button>
          </div>
        </div>

        {/* Mobile Menu */}
        {menuOpen && (
          <nav className="md:hidden mt-4 pb-2 border-t border-white/20 pt-4">
            <div className="flex flex-col gap-2">
              {menuItems.map((item) => {
                const Icon = item.icon;
                const isActive = currentPage === item.page;
                return (
                  <button
                    key={item.id}
                    onClick={() => {
                      onNavigate?.(item.page);
                      setMenuOpen(false);
                    }}
                    className={`flex items-center gap-3 px-4 py-3 rounded-lg transition-all ${
                      isActive
                        ? 'bg-[#C8102E] text-white'
                        : 'text-gray-200 hover:bg-white/10'
                    }`}
                  >
                    <Icon className="w-5 h-5" />
                    <span className="font-medium">{item.label}</span>
                  </button>
                );
              })}
              {!isAuthenticated && (
                <div className="px-4 py-2 text-xs text-gray-400 italic">
                  Connectez-vous pour voir l'historique
                </div>
              )}
              {isAuthenticated && user ? (
                <>
                  <div className="border-t border-white/20 my-2"></div>
                  <div className="px-4 py-2">
                    <p className="text-sm font-semibold text-white">{user.username}</p>
                    <p className="text-xs text-gray-300">{user.email}</p>
                  </div>
                  <button 
                    onClick={() => {
                      onNavigate?.('profile');
                      setMenuOpen(false);
                    }}
                    className="w-full flex items-center gap-3 px-4 py-3 text-left text-gray-200 hover:bg-white/10 rounded-lg transition-colors"
                  >
                    <User className="w-5 h-5" />
                    <span className="font-medium">Profil</span>
                  </button>
                  <button className="w-full flex items-center gap-3 px-4 py-3 text-left text-gray-200 hover:bg-white/10 rounded-lg transition-colors">
                    <Shield className="w-5 h-5" />
                    <span className="font-medium">Confidentialité</span>
                  </button>
                  <button
                    onClick={() => {
                      logout();
                      setMenuOpen(false);
                    }}
                    className="w-full flex items-center gap-3 px-4 py-3 text-left text-red-300 hover:bg-red-500/20 rounded-lg transition-colors"
                  >
                    <LogOut className="w-5 h-5" />
                    <span className="font-medium">Déconnexion</span>
                  </button>
                </>
              ) : (
                <button
                  onClick={() => {
                    setLoginModalMode('login');
                    setLoginModalOpen(true);
                    setMenuOpen(false);
                  }}
                  className="w-full flex items-center gap-3 px-4 py-3 text-left text-gray-200 hover:bg-white/10 rounded-lg transition-colors"
                >
                  <LogIn className="w-5 h-5" />
                  <span className="font-medium">Connexion</span>
                </button>
              )}
            </div>
          </nav>
        )}

      </div>

      {/* Login Modal */}
      <LoginModal
        isOpen={loginModalOpen}
        onClose={() => setLoginModalOpen(false)}
        initialMode={loginModalMode}
      />
    </header>
  );
};

export default Header;