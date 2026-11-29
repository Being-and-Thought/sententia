// Builds an element. The "text" attribute sets its text, so page text is never parsed as HTML.
export function el<K extends keyof HTMLElementTagNameMap>(
  tag: K, attrs: Record<string, string> = {}, ...children: (Node | string)[]
): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "text") node.textContent = v;
    else node.setAttribute(k, v);
  }
  node.append(...children);
  return node;
}

// Looks up an element the page's markup must provide, failing loudly if it is missing.
export function byId<T extends HTMLElement>(id: string, type: new () => T): T {
  const node = document.getElementById(id);
  if (!(node instanceof type)) throw new Error(`Sententia: #${id} is missing from the page`);
  return node;
}

export const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;

// A button that runs onClick. Secondary unless another class is given.
export function button(label: string, onClick: () => void, cls = "jg-secondary", ariaLabel?: string): HTMLButtonElement {
  const b = el("button", { type: "button", class: cls, text: label, ...(ariaLabel ? { "aria-label": ariaLabel } : {}) });
  b.addEventListener("click", onClick);
  return b;
}

// The file chosen in input, or null if none was. Clears the input so choosing the same file again still fires.
export function chosenFile(input: HTMLInputElement, maxBytes: number, what: string): File | null {
  const file = input.files?.[0] ?? null;
  input.value = "";
  if (file && file.size > maxBytes) throw new Error(`That file is too large to be ${what}.`);
  return file;
}
