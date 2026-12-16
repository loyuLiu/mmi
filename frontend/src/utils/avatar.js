const AVATAR_COLORS = [
  '#1677ff', '#52c41a', '#faad14', '#f5222d', '#722ed1',
  '#13c2c2', '#eb2f96', '#fa8c16', '#2f54eb', '#a0d911',
  '#fadb14', '#1890ff', '#9254de', '#36cfc9', '#ff4d4f',
  '#ff7a45', '#ffc53d', '#36cfc9', '#b37feb', '#597ef7',
]

function hashCode(str) {
  let hash = 0
  for (let i = 0; i < str.length; i++) {
    hash = str.charCodeAt(i) + ((hash << 5) - hash)
  }
  return Math.abs(hash)
}

export function getAvatarColor(name) {
  if (!name) return AVATAR_COLORS[0]
  return AVATAR_COLORS[hashCode(name) % AVATAR_COLORS.length]
}

export function getAvatarText(user) {
  const name = user?.alias || user?.username || ''
  return name.charAt(0).toUpperCase() || '?'
}
