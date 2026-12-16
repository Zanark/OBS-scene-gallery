"use strict";

const samples = [
  ["PixelPilot", "What are we playing tonight?"],
  ["MapReader", "That shortcut saved the whole run."],
  ["CoOpCat", "Ready for round two 🎮"],
  ["SavePoint", "I missed the first match. How close was it?"],
  ["ArcadeFox", "A long token wraps: checkpoint_superbonus_second_attempt"],
  ["LootLoop", "GG!"],
];
const messages = document.querySelector("#messages");
const status = document.querySelector("#chat-status");
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
let sequence = 0;
let animation;

function append(count) {
  animation?.cancel();
  const previous = messages.lastElementChild;
  const before = previous?.getBoundingClientRect().top;
  for (let i = 0; i < count; i++) {
    const [name, text] = samples[sequence++ % samples.length];
    const line = document.createElement("li");
    const author = document.createElement("strong");
    const body = document.createElement("span");
    author.textContent = name;
    body.textContent = text;
    line.append(author, body);
    messages.append(line);
  }
  while (messages.childElementCount > 30) messages.firstElementChild.remove();
  if (previous && !reducedMotion.matches) {
    const offset = before - previous.getBoundingClientRect().top;
    animation = messages.animate(
      [{ transform: `translateY(${offset}px)` }, { transform: "translateY(0)" }],
      { duration: 180, easing: "ease-out" }
    );
  }
  status.textContent = count === 1 ? "One sample message added." : `${count} sample messages added together.`;
}

document.querySelector("#next").onclick = () => append(1);
document.querySelector("#burst").onclick = () => append(5);
document.querySelector("#remove").onclick = () => {
  animation?.cancel();
  const latest = messages.lastElementChild;
  latest?.remove();
  status.textContent = latest ? "Latest sample message removed." : "No sample message to remove.";
};
document.querySelector("#reset").onclick = () => {
  animation?.cancel();
  messages.replaceChildren();
  sequence = 0;
  status.textContent = "No sample messages yet.";
};
