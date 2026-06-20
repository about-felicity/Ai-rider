// 鼠标跟随辉光：给每个 .bento-item 写入 --mouse-x / --mouse-y（供 CSS 辉光定位）
document.addEventListener("mousemove", (e) => {
  for (const item of document.querySelectorAll(".bento-item")) {
    const r = item.getBoundingClientRect();
    item.style.setProperty("--mouse-x", `${e.clientX - r.left}px`);
    item.style.setProperty("--mouse-y", `${e.clientY - r.top}px`);
  }
});
