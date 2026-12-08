(() => {
  const items = [
    ["TRANG CHỦ", "index.html", "home"], ["TẢI APP", "tai-188cm.html", "app"],
    ["ĐĂNG KÝ", "dang-ky.html", "register"], ["BẮN CÁ", "ban-ca.html", "fish"],
    ["TÀI XỈU", "tai-xiu.html", "dice"], ["LONG HỔ", "long-ho.html", "dragon"]
  ];
  const page = document.body.dataset.page || "home";
  const navLinks = items.map(([label, href, key]) => `<a href="${href}"${key === page ? ' aria-current="page"' : ""}>${label}</a>`).join("");
  const header = document.querySelector("[data-site-header]");
  const footer = document.querySelector("[data-site-footer]");
  if (header) header.innerHTML = `<a class="skip-link" href="#main-content">Bỏ qua điều hướng</a><div class="header-inner"><a class="brand" href="index.html" aria-label="188CM - Trang chủ"><img src="assets/logo.svg" alt="Logo 188CM" width="240" height="72"></a><button class="menu-toggle" type="button" aria-label="Mở menu" aria-expanded="false" aria-controls="primary-nav">☰</button><nav class="primary-nav" id="primary-nav" aria-label="Điều hướng chính">${navLinks}</nav></div>`;
  if (footer) footer.innerHTML = `<div class="footer-inner"><section class="footer-column"><h2>GIỚI THIỆU</h2><p>188CM mang đến không gian giải trí trực tuyến với nhiều danh mục trò chơi, giao diện thuận tiện và thông tin hướng dẫn rõ ràng. Hãy tìm hiểu điều khoản, chơi có trách nhiệm và lựa chọn thời gian giải trí phù hợp.</p></section><nav class="footer-column" aria-label="Menu chân trang"><h2>MENU</h2><ul class="footer-menu">${items.map(([label, href]) => `<li><a href="${href}">${label}</a></li>`).join("")}</ul></nav><section class="footer-column"><h2>LIÊN HỆ</h2><ul class="footer-contact"><li>Địa chỉ: 188CM, Thành phố Hồ Chí Minh, Việt Nam</li><li>Telegram: <a href="https://t.me/" rel="nofollow noopener">@188CM_support</a></li><li>Facebook: <a href="https://www.facebook.com/" rel="nofollow noopener">facebook.com/188CM</a></li><li>Website: <a href="https://188cm.it.com/">188cm.it.com</a></li><li>Email: <a href="mailto:support@188cm.it.com">support@188cm.it.com</a></li></ul></section></div><div class="footer-bottom">© <span data-year></span> 188CM. Thông tin trong bản demo được cung cấp cho mục đích giới thiệu.</div>`;
  const button = document.querySelector(".menu-toggle");
  const nav = document.querySelector(".primary-nav");
  if (button && nav) {
    button.addEventListener("click", () => {
      const open = button.getAttribute("aria-expanded") !== "true";
      button.setAttribute("aria-expanded", String(open));
      button.setAttribute("aria-label", open ? "Đóng menu" : "Mở menu");
      nav.classList.toggle("is-open", open);
    });
    nav.addEventListener("click", event => {
      if (event.target.closest("a")) {
        button.setAttribute("aria-expanded", "false");
        button.setAttribute("aria-label", "Mở menu");
        nav.classList.remove("is-open");
      }
    });
  }
  const year = document.querySelector("[data-year]");
  if (year) year.textContent = new Date().getFullYear();
})();
