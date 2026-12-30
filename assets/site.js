// Marca no menu a seção que está na tela.
const links = [...document.querySelectorAll('.topo nav a[href^="#"]')];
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

// O botão de cada workshop abre a inscrição com o nível já escolhido (inscricao.html?nivel=...).
const nivel = document.querySelector("#nivel");
const nivelPedido = new URLSearchParams(location.search).get("nivel");
if (nivel && [...nivel.options].some((opcao) => opcao.value === nivelPedido)) nivel.value = nivelPedido;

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

// Cadastro da newsletter no Brevo. Sem JavaScript, o formulário abre a página do próprio Brevo.
document.querySelectorAll("form[data-newsletter]").forEach((form) => {
  const botao = form.querySelector("button");
  const aviso = form.querySelector(".aviso");

  form.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    botao.disabled = true;
    aviso.textContent = "Enviando...";
    try {
      const resposta = await fetch(`${form.action}?isAjax=1`, { method: "POST", body: new FormData(form) });
      const resultado = await resposta.json();
      if (!resultado.success) throw new Error("O Brevo recusou o cadastro");
      form.reset();
      aviso.textContent = "Falta um passo: abra o e-mail que acabei de enviar e clique no link para confirmar. Se não achar, veja no spam.";
    } catch {
      aviso.textContent = "Não consegui fazer o cadastro. Confira o e-mail e tente de novo.";
    } finally {
      botao.disabled = false;
    }
  });
});

// Pontinhos que se ligam e fogem do mouse na abertura.
function initDataCanvas() {
  const canvas = document.getElementById("dataCanvas");
  if (!canvas || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

  const context = canvas.getContext("2d");
  const pointer = { x: -1000, y: -1000 };
  let points = [];
  let frame;

  function resize() {
    const rect = canvas.getBoundingClientRect();
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(rect.width * ratio);
    canvas.height = Math.round(rect.height * ratio);
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    const amount = Math.max(28, Math.min(72, Math.round(rect.width / 22)));
    points = Array.from({ length: amount }, () => ({
      x: Math.random() * rect.width,
      y: Math.random() * rect.height,
      vx: (Math.random() - 0.5) * 0.22,
      vy: (Math.random() - 0.5) * 0.22,
      radius: Math.random() * 1.5 + 0.7
    }));
  }

  function draw() {
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    context.clearRect(0, 0, width, height);

    points.forEach((point) => {
      const dx = point.x - pointer.x;
      const dy = point.y - pointer.y;
      const distance = Math.hypot(dx, dy);
      if (distance < 150 && distance > 0) {
        point.x += (dx / distance) * 0.65;
        point.y += (dy / distance) * 0.65;
      }
      point.x += point.vx;
      point.y += point.vy;
      if (point.x < 0 || point.x > width) point.vx *= -1;
      if (point.y < 0 || point.y > height) point.vy *= -1;
    });

    for (let i = 0; i < points.length; i += 1) {
      for (let k = i + 1; k < points.length; k += 1) {
        const distance = Math.hypot(points[i].x - points[k].x, points[i].y - points[k].y);
        if (distance < 115) {
          context.strokeStyle = `rgba(0, 245, 160, ${0.15 * (1 - distance / 115)})`;
          context.lineWidth = 1;
          context.beginPath();
          context.moveTo(points[i].x, points[i].y);
          context.lineTo(points[k].x, points[k].y);
          context.stroke();
        }
      }
    }

    points.forEach((point) => {
      context.fillStyle = "rgba(232, 232, 240, 0.65)";
      context.beginPath();
      context.arc(point.x, point.y, point.radius, 0, Math.PI * 2);
      context.fill();
    });
    frame = requestAnimationFrame(draw);
  }

  canvas.parentElement.addEventListener("pointermove", (event) => {
    const rect = canvas.getBoundingClientRect();
    pointer.x = event.clientX - rect.left;
    pointer.y = event.clientY - rect.top;
  });
  canvas.parentElement.addEventListener("pointerleave", () => {
    pointer.x = -1000;
    pointer.y = -1000;
  });
  window.addEventListener("resize", resize);
  document.addEventListener("visibilitychange", () => {
    cancelAnimationFrame(frame);
    if (!document.hidden) draw();
  });
  resize();
  draw();
}

initDataCanvas();

// Contagem de visitas (GoatCounter), só no site publicado.
const codigo = document.querySelector('meta[name="goatcounter-code"]')?.content;
if (codigo && location.hostname.endsWith("thyfani.com.br")) {
  const contador = document.createElement("script");
  contador.async = true;
  contador.src = "https://gc.zgo.at/count.js";
  contador.dataset.goatcounter = `https://${codigo}.goatcounter.com/count`;
  document.body.appendChild(contador);
}
