// Marca no menu a seção que está na tela.
const links = [...document.querySelectorAll(".topo nav a")];
const secoes = links.map((link) => document.querySelector(link.hash));

function marcarSecao() {
  const limite = window.innerHeight * 0.4;
  const noFim = window.innerHeight + window.scrollY >= document.body.scrollHeight - 4;
  const atual = noFim
    ? secoes.at(-1)
    : secoes.filter((secao) => secao.getBoundingClientRect().top <= limite).at(-1);
  links.forEach((link, i) => link.classList.toggle("atual", secoes[i] === atual));
}

window.addEventListener("scroll", marcarSecao, { passive: true });
window.addEventListener("resize", marcarSecao);
marcarSecao();

// O botão de cada workshop já escolhe o nível no formulário de inscrição.
document.querySelectorAll("[data-nivel]").forEach((botao) => {
  botao.addEventListener("click", () => {
    document.querySelector("#nivel").value = botao.dataset.nivel;
  });
});

// Envia os formulários sem sair do site e confirma em português.
document.querySelectorAll("form[data-sucesso]").forEach((form) => {
  const botao = form.querySelector("button");
  const aviso = form.querySelector(".aviso");

  form.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    botao.disabled = true;
    aviso.textContent = "Enviando...";
    try {
      const resposta = await fetch(form.action, {
        method: "POST",
        body: new FormData(form),
        headers: { Accept: "application/json" },
      });
      if (!resposta.ok) throw new Error(`Formspree respondeu ${resposta.status}`);
      form.reset();
      aviso.textContent = form.dataset.sucesso;
    } catch {
      aviso.textContent = "Não consegui enviar. Tente de novo ou me chame no LinkedIn.";
    } finally {
      botao.disabled = false;
    }
  });
});

// Contagem de visitas (GoatCounter), só no site publicado.
const codigo = document.querySelector('meta[name="goatcounter-code"]')?.content;
if (codigo && location.hostname.endsWith("thyfani.com.br")) {
  const contador = document.createElement("script");
  contador.async = true;
  contador.src = "https://gc.zgo.at/count.js";
  contador.dataset.goatcounter = `https://${codigo}.goatcounter.com/count`;
  document.body.appendChild(contador);
}
