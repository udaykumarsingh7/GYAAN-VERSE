import api from './api';

export async function fetchProfile() {
  const { data } = await api.get('/profile');
  return data.profile;
}

export async function updateProfile(payload) {
  const { data } = await api.patch('/profile', payload);
  return data.profile;
}
