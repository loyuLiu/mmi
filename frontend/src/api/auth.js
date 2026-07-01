import http from './index'

export const login = (username, password) =>
  http.post('/accounts/login/', { username, password })

export const refreshToken = (refresh) =>
  http.post('/accounts/refresh/', { refresh })

export const fetchMe = () => http.get('/accounts/me/')
