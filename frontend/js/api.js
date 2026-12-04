export async function api(path, options={}) {
  const response = await fetch(`/api${path}`, { ...options, headers: {'Content-Type':'application/json', 'X-Guarderia':'1', ...options.headers} });
  const data = await response.json();
  if (!response.ok) {
    if (response.status === 401 && !path.startsWith('/auth/')) window.dispatchEvent(new Event('sesion-vencida'));
    const detail = data.detail;
    throw new Error(typeof detail === 'string' ? detail : Array.isArray(detail) ? detail.map(e=>`${e.loc?.at(-1) ?? 'Campo'}: ${e.msg}`).join(' · ') : 'No se pudo completar la operación.');
  }
  return data;
}
