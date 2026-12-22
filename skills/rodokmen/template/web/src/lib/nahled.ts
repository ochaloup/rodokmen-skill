// Náhled obrázku v okně nad stránkou: klik na odkaz na obrázek (stejný web) ho ukáže v <dialog>, stránka zůstane.

export const PRIPONY = /\.(jpe?g|png|gif|webp|avif|svg)$/i;

export function jeObrazek(href: string | null | undefined, origin: string): boolean {
  if (!href) return false;
  let u: URL;
  try { u = new URL(href, origin + '/'); } catch { return false; }
  return u.origin === origin && PRIPONY.test(u.pathname);
}

export interface Klik { button: number; ctrlKey: boolean; metaKey: boolean; shiftKey: boolean; altKey: boolean; defaultPrevented?: boolean }

export function obycejnyKlik(e: Klik): boolean {
  return e.button === 0 && !e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey && !e.defaultPrevented;
}

export interface OdkazInfo { href: string; download?: boolean; nahled?: string | null; popisek?: string | null; alt?: string | null }

/** Co ukázat po kliku: adresa obrázku a popisek, nebo null (nechat prohlížeč otevřít odkaz). */
export function coUkazat(odkaz: OdkazInfo, e: Klik, origin: string): { src: string; popis: string } | null {
  if (!obycejnyKlik(e) || odkaz.download || odkaz.nahled === 'ne' || !jeObrazek(odkaz.href, origin)) return null;
  return { src: odkaz.href, popis: (odkaz.popisek || odkaz.alt || '').trim() };
}

export function init(doc: Document): void {
  const origin = doc.location.origin;
  let dlg: HTMLDialogElement | null = null;
  const okno = (): HTMLDialogElement => {
    if (dlg) return dlg;
    dlg = doc.createElement('dialog');
    dlg.className = 'nahled';
    dlg.innerHTML = '<button type="button" class="nahled-zavrit" aria-label="Zavřít">×</button>'
      + '<div class="nahled-plocha"><img alt="" /></div><p class="nahled-popis"></p>'
      + '<p class="nahled-odkaz"><a target="_blank" rel="noopener">Otevřít v nové kartě</a> · klik na obrázek: skutečná velikost</p>';
    const d = dlg;
    d.querySelector('.nahled-zavrit')!.addEventListener('click', () => d.close());
    const img = d.querySelector('img')!;
    img.addEventListener('click', () => d.classList.toggle('plna'));
    img.addEventListener('load', () => d.classList.remove('nacita'));
    img.addEventListener('error', () => d.classList.remove('nacita'));
    d.addEventListener('click', (ev) => { if (ev.target === d) d.close(); });
    d.addEventListener('close', () => { d.classList.remove('plna'); doc.body.classList.remove('nahled-otevren'); });
    doc.body.appendChild(d);
    return d;
  };
  doc.addEventListener('click', (ev) => {
    const a = (ev.target as Element | null)?.closest?.('a[href]') as HTMLAnchorElement | null;
    if (!a) return;
    const fig = a.closest('figure');
    const co = coUkazat({
      href: a.href, download: a.hasAttribute('download'), nahled: a.dataset.nahled,
      popisek: fig?.querySelector('figcaption')?.textContent, alt: a.querySelector('img')?.getAttribute('alt'),
    }, ev, origin);
    if (!co) return;
    ev.preventDefault();
    const d = okno();
    const img = d.querySelector('img')!;
    // starý obrázek by do načtení nového zůstal vidět – okno je schované, dokud nový nepřijde
    if (img.getAttribute('src') !== co.src) d.classList.add('nacita');
    img.setAttribute('src', co.src);
    d.querySelector('img')!.setAttribute('alt', co.popis);
    d.querySelector('.nahled-popis')!.textContent = co.popis;
    d.querySelector('.nahled-odkaz a')!.setAttribute('href', co.src);
    doc.body.classList.add('nahled-otevren');
    d.showModal();
  });
}
