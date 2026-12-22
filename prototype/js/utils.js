/*
 * utils.js - small helpers shared by every page script.
 * No framework: plain DOM helpers only. Text is always inserted with textContent
 * (never innerHTML) so user-typed content cannot inject markup.
 */
const Utils = (() => {
  'use strict';

  // Site root, worked out from this file's own URL (<root>/js/utils.js), so links built in
  // JavaScript are right from every folder and also work when opened from disk.
  const scriptSrc = (document.currentScript && document.currentScript.src) || '';
  const root = scriptSrc ? new URL('../', scriptSrc).href : '';

  /** Absolute URL for a path written relative to the site root, e.g. url('movies/movies.html'). */
  function url(path) {
    return root ? new URL(path, root).href : path;
  }

  /**
   * h('div', { class: 'card', hidden: true }, 'text', otherNode, [more, nodes])
   * Builds an element. Attribute values: false/null are skipped, true becomes an empty attribute.
   */
  function h(tag, attrs, ...children) {
    const el = document.createElement(tag);
    Object.keys(attrs || {}).forEach((key) => {
      const value = attrs[key];
      if (value === false || value === null || value === undefined) return;
      if (key === 'class') el.className = value;
      else if (key === 'text') el.textContent = value;
      else el.setAttribute(key, value === true ? '' : value);
    });
    const add = (child) => {
      if (child === null || child === undefined || child === false) return;
      if (Array.isArray(child)) child.forEach(add);
      else el.appendChild(child instanceof Node ? child : document.createTextNode(String(child)));
    };
    children.forEach(add);
    return el;
  }

  const qs = (selector, scope) => (scope || document).querySelector(selector);
  const qsa = (selector, scope) => Array.from((scope || document).querySelectorAll(selector));

  function clear(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
    return node;
  }

  function getParam(name) {
    return new URLSearchParams(window.location.search).get(name);
  }

  const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

  /** '2026-10-28' -> '28 Oct 2026' (parsed by hand so time zones can't shift the day). */
  function formatDate(iso) {
    const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso || ''));
    if (!match) return '';
    return Number(match[3]) + ' ' + MONTHS[Number(match[2]) - 1] + ' ' + match[1];
  }

  /** Today's date as YYYY-MM-DD in the visitor's local time. */
  function todayISO() {
    const d = new Date();
    const pad = (n) => String(n).padStart(2, '0');
    return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  }

  /** 4 -> ★★★★☆ */
  function stars(rating) {
    const n = Math.max(0, Math.min(5, Math.round(Number(rating) || 0)));
    return '\u2605'.repeat(n) + '\u2606'.repeat(5 - n);
  }

  const normalize = (text) => String(text === null || text === undefined ? '' : text).trim().toLowerCase();

  function truncate(text, max) {
    const s = String(text || '');
    return s.length > max ? s.slice(0, max - 1).trimEnd() + '\u2026' : s;
  }

  /** Shows a status message in an element (class form-message--success / --error). */
  function showMessage(el, text, type) {
    if (!el) return;
    el.textContent = text;
    el.className = 'form-message form-message--' + (type || 'success');
    el.hidden = false;
  }
  function hideMessage(el) {
    if (!el) return;
    el.textContent = '';
    el.hidden = true;
  }

  /**
   * Inline error messages for a form's inputs. After each field an (initially empty)
   * <p class="field-error"> shows the browser's validation message, including
   * setCustomValidity text. Radios and checkboxes are left to the browser.
   */
  function enableInlineErrors(form) {
    qsa('input, select, textarea', form).forEach((field) => {
      if (!field.id || field.type === 'radio' || field.type === 'checkbox' || field.type === 'hidden') return;
      let box = qs('[data-error-for="' + field.id + '"]', form);
      if (!box) {
        box = h('p', { class: 'field-error', 'data-error-for': field.id, 'aria-live': 'polite' });
        field.insertAdjacentElement('afterend', box);
      }
      // Chrome's own text for a pattern mismatch is generic, so show the field's title instead.
      const messageFor = () => (field.validity.patternMismatch && field.title ? field.title : field.validationMessage);
      field.addEventListener('invalid', () => { box.textContent = messageFor(); });
      const refresh = () => {
        if (box.textContent && field.checkValidity()) box.textContent = '';
      };
      field.addEventListener('input', refresh);
      field.addEventListener('change', refresh);
      field.addEventListener('blur', () => { if (field.value !== '') field.checkValidity(); });
    });
  }

  /** Current ?page= value, kept between 1 and totalPages. */
  function currentPage(totalPages) {
    const raw = getParam('page') || '1';
    const wanted = /^\d+$/.test(raw) ? Math.max(1, Number(raw)) : 1;
    return Math.min(wanted, Math.max(1, totalPages));
  }

  /** Fills a <nav> with Previous / page numbers / Next links that keep every other URL parameter. */
  function renderPager(nav, page, totalPages) {
    if (!nav) return;
    clear(nav);
    nav.hidden = totalPages < 2;
    if (nav.hidden) return;
    const hrefFor = (n) => {
      const target = new URL(window.location.href);
      target.searchParams.delete('notice');
      if (n === 1) target.searchParams.delete('page'); else target.searchParams.set('page', n);
      return target.href;
    };
    if (page > 1) nav.appendChild(h('a', { class: 'btn btn--small btn--light', href: hrefFor(page - 1) }, '\u2190 Previous'));
    for (let n = 1; n <= totalPages; n++) {
      nav.appendChild(h('a', {
        class: 'page-number' + (n === page ? ' page-number--current' : ''),
        href: hrefFor(n), 'aria-current': n === page ? 'page' : false
      }, n));
    }
    if (page < totalPages) nav.appendChild(h('a', { class: 'btn btn--small btn--light', href: hrefFor(page + 1) }, 'Next \u2192'));
    nav.appendChild(h('span', { class: 'page-label' }, 'Page ' + page + ' of ' + totalPages));
  }

  return { url, h, qs, qsa, clear, getParam, formatDate, todayISO, stars, normalize, truncate, showMessage, hideMessage, enableInlineErrors, currentPage, renderPager };
})();
