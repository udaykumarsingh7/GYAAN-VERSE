import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { isSupabaseConfigured, supabase } from '../config/supabase';
import { fetchProfile } from '../services/profileService';

const AuthContext = createContext(null);

function mapSupabaseAuthError(error) {
  const msg = (error?.message || '').toLowerCase();
  if (msg.includes('invalid login credentials')) {
    return 'Invalid email or password. Please check your credentials and try again.';
  }
  if (msg.includes('email not confirmed')) {
    return 'Email not confirmed. Check your inbox for the confirmation link, or confirm the user in Supabase Auth.';
  }
  if (msg.includes('user already registered')) {
    return 'An account with this email already exists.';
  }
  if (msg.includes('password should be at least')) {
    return 'Password must be at least 8 characters long.';
  }
  return error?.message || 'Authentication failed. Please try again.';
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(isSupabaseConfigured);
  const [profileError, setProfileError] = useState('');

  const refreshProfile = useCallback(async () => {
    if (!supabase) {
      setProfile(null);
      return null;
    }
    const {
      data: { session },
    } = await supabase.auth.getSession();
    if (!session?.user) {
      setProfile(null);
      return null;
    }
    try {
      setProfileError('');
      const data = await fetchProfile();
      setProfile(data);
      return data;
    } catch (err) {
      setProfileError(
        err?.response?.data?.error?.message ||
          'Could not load your server profile. Verify the Flask backend is running.'
      );
      return null;
    }
  }, []);

  useEffect(() => {
    if (!isSupabaseConfigured || !supabase) {
      setLoading(false);
      return undefined;
    }

    supabase.auth.getSession().then(async ({ data: { session } }) => {
      const currentUser = session?.user ?? null;
      setUser(currentUser);
      if (currentUser) {
        await refreshProfile();
      }
      setLoading(false);
    });

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange(async (_event, session) => {
      const currentUser = session?.user ?? null;
      setUser(currentUser);
      if (currentUser) {
        await refreshProfile();
      } else {
        setProfile(null);
        setProfileError('');
      }
      setLoading(false);
    });

    return () => subscription.unsubscribe();
  }, [refreshProfile]);

  async function register({ fullName, email, password }) {
    if (!supabase) {
      throw new Error('Supabase is not configured yet. Add your credentials to frontend/.env.');
    }
    const { data, error } = await supabase.auth.signUp({
      email: email.trim(),
      password,
      options: {
        data: { full_name: fullName.trim() },
      },
    });
    if (error) {
      throw new Error(mapSupabaseAuthError(error));
    }
    if (data.session?.user) {
      setUser(data.session.user);
      await refreshProfile();
    }
    return { user: data.user, needsEmailConfirmation: !data.session };
  }

  async function resendConfirmation(email) {
    if (!supabase) {
      throw new Error('Supabase is not configured yet.');
    }
    const { error } = await supabase.auth.resend({
      type: 'signup',
      email: email.trim(),
    });
    if (error) {
      throw new Error(mapSupabaseAuthError(error));
    }
  }

  async function login({ email, password }) {
    if (!supabase) {
      throw new Error('Supabase is not configured yet. Add your credentials to frontend/.env.');
    }
    const { data, error } = await supabase.auth.signInWithPassword({
      email: email.trim(),
      password,
    });
    if (error) {
      throw new Error(mapSupabaseAuthError(error));
    }
    return data.user;
  }

  async function logout() {
    if (!supabase) return;
    await supabase.auth.signOut();
    setUser(null);
    setProfile(null);
    setProfileError('');
  }

  async function resetPassword(email) {
    if (!supabase) {
      throw new Error('Supabase is not configured yet. Add your credentials to frontend/.env.');
    }
    const { error } = await supabase.auth.resetPasswordForEmail(email.trim(), {
      redirectTo: `${window.location.origin}/login`,
    });
    if (error) {
      throw new Error(mapSupabaseAuthError(error));
    }
  }

  const value = {
    user,
    profile,
    setProfile,
    loading,
    profileError,
    isSupabaseConfigured,
    register,
    login,
    logout,
    resetPassword,
    resendConfirmation,
    refreshProfile,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return ctx;
}
