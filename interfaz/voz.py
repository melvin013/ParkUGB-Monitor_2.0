"""Alertas de voz con la Web Speech API del navegador (no usa internet ni APIs externas)."""
import json


def html_voz(voz_id, texto):
    """Componente invisible: dice `texto` una sola vez por cada `voz_id` nuevo.
    Elige la voz en español más natural del dispositivo y habla por frases con tono alegre y variado
    (más agudo y rápido en las exclamaciones, que suben al final en las preguntas)."""
    return f"""<script>
(function() {{
  var id = {json.dumps(str(voz_id))}, texto = {json.dumps(texto)};
  if (!texto) return;
  try {{ if (localStorage.getItem('parkugb_voz') === id) return; localStorage.setItem('parkugb_voz', id); }} catch (e) {{}}
  if (!('speechSynthesis' in window)) return;
  var synth = window.speechSynthesis;
  var preferidas = ['paulina', 'mónica', 'monica', 'sabina', 'dalia', 'helena', 'lucía', 'lucia', 'paloma', 'google español de estados unidos', 'google español'];
  function puntos(v) {{
    var n = v.name.toLowerCase(), p = 0, i;
    if (/es[-_](mx|us|419)/i.test(v.lang)) p += 3;
    for (i = 0; i < preferidas.length; i++) if (n.indexOf(preferidas[i]) >= 0) {{ p += 6 - Math.min(i, 5); break; }}
    if (v.localService) p += 2;
    return p;
  }}
  function elegir() {{
    var es = (synth.getVoices() || []).filter(function(v) {{ return /^es/i.test(v.lang); }});
    es.sort(function(a, b) {{ return puntos(b) - puntos(a); }});
    return es[0] || null;
  }}
  function decir() {{
    var voz = elegir();
    var partes = texto.match(/[^.!?]+[.!?]*/g) || [texto];
    synth.cancel();
    partes.forEach(function(parte, i) {{
      parte = parte.trim();
      if (!parte) return;
      var u = new SpeechSynthesisUtterance(parte);
      u.lang = voz ? voz.lang : 'es-MX';
      if (voz) u.voice = voz;
      u.volume = 1;
      if (parte.indexOf('!') >= 0) {{ u.pitch = 1.3; u.rate = 1.12; }}
      else if (parte.indexOf('?') >= 0) {{ u.pitch = 1.28; u.rate = 1.05; }}
      else {{ u.pitch = 1.12; u.rate = 1.04; }}
      u.pitch += (i % 2) * 0.06;
      synth.speak(u);
    }});
  }}
  if ((synth.getVoices() || []).length) decir();
  else {{
    var listo = false;
    var ir = function() {{ if (!listo) {{ listo = true; decir(); }} }};
    synth.onvoiceschanged = ir;
    setTimeout(ir, 700);
  }}
}})();
</script>"""


def frase_a_decir(lleno, moto_lleno, previo, ahora, ultima, repetir=30):
    """Decide qué alerta decir. `previo` = (lleno, moto_lleno) de la revisión anterior.
    Dice la alerta al llenarse y la repite cada `repetir` s mientras siga lleno. Devuelve el texto o ''."""
    from datos.config import FRASE_ALERTA, FRASE_ALERTA_MOTOS
    p_lleno, p_moto = previo
    if lleno and (not p_lleno or ahora - ultima > repetir):
        return FRASE_ALERTA
    if moto_lleno and (not p_moto or ahora - ultima > repetir):
        return FRASE_ALERTA_MOTOS
    return ""
