/** Busca JSON; em caso de falha, lança um erro com mensagem para a tela. */
export async function get(path, params) {
  let response;
  try {
    response = await fetch(`${path}?${new URLSearchParams(params)}`);
  } catch {
    throw new Error("Sem conexão com o servidor. Verifique a internet e tente de novo.");
  }
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(
      typeof body.detail === "string" ? body.detail : "O servidor falhou. Tente de novo em instantes.",
    );
  }
  return response.json();
}
