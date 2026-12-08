const links=[['TRANG CHỦ','/','home'],['TẢI APP','/tai-vnd88','download'],['ĐĂNG KÝ','/dang-ky','register'],['GAME BÀI','/game-bai','gamebai'],['NỔ HŨ','/no-hu','nohu'],['BẮN CÁ','/ban-ca','banca']];
function header(active='home'){const nav=links.map(([label,url,key])=>`<a href="${url}" ${active===key?'aria-current="page"':''}>${label}</a>`).join('');return `<header><div class="header-inner"><a class="brand" href="/" aria-label="VND88 trang chủ"><img class="brand-logo" src="https://vnd88game.it.com/assets/vnd88-logo.webp?v=2" alt="VND88" title="Logo VND88" data-subject="Logo thương hiệu VND88"></a><button class="menu-toggle" type="button" aria-expanded="false" aria-controls="site-nav">MENU ☰</button><nav class="nav" id="site-nav" aria-label="Menu chính">${nav}</nav></div></header>`}
function footer(){return `<footer><div class="wrap footer-grid"><section><h2>GIỚI THIỆU</h2><p>VND88 cung cấp thông tin về thương hiệu, các dòng trò chơi, tính năng nền tảng và hướng dẫn sử dụng. Người dùng có thể tìm hiểu cách đăng ký tài khoản, tải ứng dụng, khám phá Game Bài, Bắn Cá, Nổ Hũ và tham khảo hướng dẫn xử lý những vấn đề thường gặp. Nội dung tập trung vào thông tin liên quan đến VND88, giúp người dùng hiểu rõ hơn về sản phẩm và quy trình sử dụng.</p></section><section><h2>MENU</h2><ul>${links.map(([label,url])=>`<li><a href="${url}">${label}</a></li>`).join("")}</ul></section><section><h2>LIÊN HỆ</h2><ul><li>Địa chỉ: 128/6 Đ. Nguyễn Văn Trỗi, Phường 8, Quận Phú Nhuận, Hồ Chí Minh, Việt Nam</li><li>Website: <a href="https://vnd88game.it.com">https://vnd88game.it.com</a></li><li>Email: <a href="mailto:alenchou7@gmail.com">alenchou7@gmail.com</a></li><li>Telegram: <a href="https://t.me/c_vnd88">https://t.me/c_vnd88</a></li><li>Facebook: <a href="https://www.facebook.com/vnd88guide">https://www.facebook.com/vnd88guide</a></li><li>YouTube: <a href="https://www.youtube.com/@vnd88guide">https://www.youtube.com/@vnd88guide</a></li></ul></section></div><div class="wrap copyright">© 2026 VND88. Nội dung demo dành cho mục đích giới thiệu.</div></footer>`}
document.body.insertAdjacentHTML("beforeend", `<a class="telegram-float" href="https://t.me/c_vnd88" target="_blank" rel="noopener noreferrer" aria-label="Liên hệ VND88 qua Telegram"><img src="/assets/telegram.webp" alt="Telegram" title="Liên hệ VND88 qua Telegram"></a>`);document.querySelectorAll('[data-site-header]').forEach(el=>el.innerHTML=header(el.dataset.active));document.querySelectorAll('[data-site-footer]').forEach(el=>el.innerHTML=footer());document.addEventListener('click',e=>{const b=e.target.closest('.menu-toggle');const n=document.getElementById('site-nav');if(b&&n){const open=n.classList.toggle('is-open');b.setAttribute('aria-expanded',String(open));b.textContent=open?'ĐÓNG ×':'MENU ☰';return}if(n?.classList.contains('is-open')&&!n.contains(e.target)){n.classList.remove('is-open');const toggle=document.querySelector('.menu-toggle');if(toggle){toggle.setAttribute('aria-expanded','false');toggle.textContent='MENU ☰'}}});

function buildArticleToc(){
  const headerMount=document.querySelector('[data-site-header]');
  if(!headerMount||headerMount.dataset.active==='home')return;
  const article=document.querySelector('article.article-card');
  if(!article)return;
  const headings=[...article.querySelectorAll('h2,h3')];
  if(!headings.length)return;
  const nav=document.createElement('nav');
  nav.className='article-toc';
  nav.setAttribute('aria-label','Mục lục bài viết');
  const title=document.createElement('h2');
  title.className='article-toc-title';
  title.textContent='Mục lục bài viết';
  const list=document.createElement('ol');
  nav.append(title,list);
  let currentItem=null,sublist=null;
  const makeId=text=>text.normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/g,'d').replace(/Đ/g,'D').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
  headings.forEach((heading,index)=>{
    if(!heading.id){let base=makeId(heading.textContent)||`section-${index+1}`,id=base,n=2;while(document.getElementById(id))id=`${base}-${n++}`;heading.id=id;}
    const item=document.createElement('li'),link=document.createElement('a');
    link.href=`#${heading.id}`;link.textContent=heading.textContent.trim();item.append(link);
    if(heading.tagName==='H2'){list.append(item);currentItem=item;sublist=null;}
    else if(currentItem){if(!sublist){sublist=document.createElement('ol');currentItem.append(sublist);}sublist.append(item);}
    else list.append(item);
  });
  const introImage=article.querySelector('figure.article-figure'),meta=article.querySelector('.article-meta'),h1=article.querySelector('h1');
  (introImage||meta||h1||article.firstChild).after(nav);
}
buildArticleToc();
