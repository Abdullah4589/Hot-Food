(function () {
  'use strict';

  function getCsrfToken() {
    var meta = document.querySelector('meta[name="csrf-token"]');
    if (meta && meta.content && meta.content !== 'NOTPROVIDED') {
      return meta.content;
    }
    var match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    return match ? decodeURIComponent(match[1]) : '';
  }

  function formatMoney(value) {
    var num = Number(value);
    if (!Number.isFinite(num)) {
      return '0.00';
    }
    return num.toFixed(2);
  }

  function resolveItemUrl(template, productId, fallbackPrefix) {
    if (template) {
      return template.replace(/\/0\/?$/, '/' + encodeURIComponent(productId) + '/');
    }
    return fallbackPrefix + encodeURIComponent(productId) + '/';
  }

  document.addEventListener('DOMContentLoaded', function () {
    var drawer = document.getElementById('cart-drawer');
    var backdrop = document.getElementById('cart-drawer-backdrop');
    var openTriggers = document.querySelectorAll('[data-drawer-open]');
    var closeTriggers = document.querySelectorAll('[data-drawer-close]');
    var countBadges = document.querySelectorAll('[data-cart-count]');
    var toastRegion = document.querySelector('[data-toast-region]');

    var drawerItemsEl = document.querySelector('[data-drawer-items]');
    var drawerEmptyEl = document.querySelector('[data-drawer-empty]');
    var drawerSubtotalEl = document.querySelector('[data-drawer-subtotal]');
    var drawerDiscountRowEl = document.querySelector('[data-drawer-discount-row]');
    var drawerDiscountLabelEl = document.querySelector('[data-drawer-discount-label]');
    var drawerDiscountEl = document.querySelector('[data-drawer-discount]');
    var drawerTotalEl = document.querySelector('[data-drawer-total]');
    var drawerDeliveryEl = document.querySelector('[data-drawer-delivery]');
    var drawerCouponForm = document.querySelector('[data-drawer-coupon-form]');
    var drawerCouponInput = document.querySelector('[data-drawer-coupon-input]');
    var drawerCouponClear = document.querySelector('[data-drawer-coupon-clear]');
    var drawerCouponFeedback = document.querySelector('[data-drawer-coupon-feedback]');

    var stateUrl = (drawer && drawer.dataset.stateUrl) || '/cart/api/state/';
    var couponUrl = (drawer && drawer.dataset.couponUrl) || '/cart/api/coupon/';
    var updateTemplate = (drawer && drawer.dataset.updateUrlTemplate) || '';
    var removeTemplate = (drawer && drawer.dataset.removeUrlTemplate) || '';

    var lastFocusedEl = null;
    var toastTimer = null;

    function showToast(message) {
      if (!toastRegion || !message) {
        return;
      }
      toastRegion.textContent = '';
      var toast = document.createElement('div');
      toast.className = 'toast';
      toast.setAttribute('role', 'status');
      toast.textContent = message;
      toastRegion.appendChild(toast);

      if (toastTimer) {
        window.clearTimeout(toastTimer);
      }
      toastTimer = window.setTimeout(function () {
        toastRegion.textContent = '';
      }, 3200);
    }

    function apiRequest(url, options) {
      var opts = options || {};
      var method = opts.method || 'GET';
      var headers = {
        Accept: 'application/json',
        'X-Requested-With': 'XMLHttpRequest'
      };
      var fetchOpts = {
        method: method,
        credentials: 'same-origin',
        headers: headers
      };
      if (method !== 'GET') {
        headers['Content-Type'] = 'application/json';
        headers['X-CSRFToken'] = getCsrfToken();
        fetchOpts.body = JSON.stringify(opts.body || {});
      }

      return fetch(url, fetchOpts).then(function (response) {
        return response.json().catch(function () {
          return {};
        }).then(function (data) {
          if (!response.ok) {
            var err = new Error(data.error || 'Request failed.');
            err.data = data;
            err.status = response.status;
            throw err;
          }
          return data;
        });
      });
    }

    function updateHeaderBadges(itemCount) {
      var text = String(itemCount || 0);
      countBadges.forEach(function (badge) {
        badge.textContent = text;
      });
    }

    function setCouponFeedback(message, isError) {
      if (!drawerCouponFeedback) {
        return;
      }
      if (!message) {
        drawerCouponFeedback.hidden = true;
        drawerCouponFeedback.textContent = '';
        drawerCouponFeedback.className = '';
        return;
      }
      drawerCouponFeedback.hidden = false;
      drawerCouponFeedback.textContent = message;
      drawerCouponFeedback.className = isError ? 'alert-error' : 'alert-success';
    }

    function buildItemNode(item) {
      var row = document.createElement('article');
      row.className = 'drawer-item';

      var thumbWrap = document.createElement('div');
      thumbWrap.className = 'drawer-item__thumb';
      if (item.image_url) {
        var img = document.createElement('img');
        img.src = item.image_url;
        img.alt = item.name || 'Dish';
        thumbWrap.appendChild(img);
      } else {
        var placeholder = document.createElement('div');
        placeholder.className = 'dish-placeholder';
        placeholder.textContent = 'Hot-Food';
        thumbWrap.appendChild(placeholder);
      }

      var content = document.createElement('div');

      var top = document.createElement('div');
      top.className = 'drawer-item__top';

      var titleLink = document.createElement('a');
      titleLink.className = 'drawer-item__title';
      titleLink.href = item.url || '#';
      titleLink.textContent = item.name || 'Dish';

      var lineTotal = document.createElement('strong');
      lineTotal.textContent = '$' + formatMoney(item.total_price);

      top.appendChild(titleLink);
      top.appendChild(lineTotal);

      var unitPrice = document.createElement('p');
      unitPrice.className = 'drawer-item__price';
      unitPrice.textContent = '$' + formatMoney(item.price) + ' each';

      var controls = document.createElement('div');
      controls.className = 'drawer-item__controls';

      var stepper = document.createElement('div');
      stepper.className = 'stepper';

      var decBtn = document.createElement('button');
      decBtn.type = 'button';
      decBtn.textContent = '-';
      decBtn.setAttribute('aria-label', 'Decrease quantity of ' + (item.name || 'item'));
      decBtn.addEventListener('click', function () {
        updateItemQuantity(item.product_id, -1);
      });

      var qtySpan = document.createElement('span');
      qtySpan.textContent = String(item.quantity || 1);

      var incBtn = document.createElement('button');
      incBtn.type = 'button';
      incBtn.textContent = '+';
      incBtn.setAttribute('aria-label', 'Increase quantity of ' + (item.name || 'item'));
      incBtn.addEventListener('click', function () {
        updateItemQuantity(item.product_id, 1);
      });

      stepper.appendChild(decBtn);
      stepper.appendChild(qtySpan);
      stepper.appendChild(incBtn);

      var removeBtn = document.createElement('button');
      removeBtn.type = 'button';
      removeBtn.className = 'drawer-remove';
      removeBtn.textContent = 'Remove';
      removeBtn.setAttribute('aria-label', 'Remove ' + (item.name || 'item'));
      removeBtn.addEventListener('click', function () {
        removeItem(item.product_id);
      });

      controls.appendChild(stepper);
      controls.appendChild(removeBtn);

      content.appendChild(top);
      content.appendChild(unitPrice);
      content.appendChild(controls);

      row.appendChild(thumbWrap);
      row.appendChild(content);
      return row;
    }

    function renderCartState(data) {
      if (!data) {
        return;
      }
      updateHeaderBadges(data.item_count);

      if (drawerDeliveryEl && data.estimated_delivery) {
        drawerDeliveryEl.textContent = data.estimated_delivery;
      }
      if (drawerSubtotalEl) {
        drawerSubtotalEl.textContent = '$' + formatMoney(data.subtotal);
      }
      if (drawerTotalEl) {
        drawerTotalEl.textContent = '$' + formatMoney(data.total);
      }

      var discountPercent = Number(data.discount_percent || 0);
      if (drawerDiscountRowEl && drawerDiscountEl) {
        if (discountPercent > 0) {
          drawerDiscountRowEl.hidden = false;
          if (drawerDiscountLabelEl) {
            drawerDiscountLabelEl.textContent =
              'Promo (' + (data.coupon_code || 'DISCOUNT') + ' -' + discountPercent + '%)';
          }
          drawerDiscountEl.textContent = '-$' + formatMoney(data.discount_amount);
        } else {
          drawerDiscountRowEl.hidden = true;
        }
      }

      if (drawerCouponInput && typeof data.coupon_code === 'string') {
        drawerCouponInput.value = data.coupon_code;
      }
      if (drawerCouponClear) {
        drawerCouponClear.hidden = !(data.coupon_code && discountPercent > 0);
      }

      if (!drawerItemsEl || !drawerEmptyEl) {
        return;
      }
      drawerItemsEl.textContent = '';
      var items = Array.isArray(data.items) ? data.items : [];
      if (items.length === 0) {
        drawerEmptyEl.hidden = false;
        drawerItemsEl.hidden = true;
      } else {
        drawerEmptyEl.hidden = true;
        drawerItemsEl.hidden = false;
        items.forEach(function (item) {
          drawerItemsEl.appendChild(buildItemNode(item));
        });
      }
    }

    function hydrateDrawer() {
      return apiRequest(stateUrl, { method: 'GET' })
        .then(renderCartState)
        .catch(function () {
          // Keep existing rendered fallback quietly on transient errors
        });
    }

    function openDrawer() {
      if (!drawer || !backdrop) {
        return;
      }
      lastFocusedEl = document.activeElement;
      drawer.classList.add('is-open');
      backdrop.classList.add('is-open');
      drawer.setAttribute('aria-hidden', 'false');
      openTriggers.forEach(function (btn) {
        btn.setAttribute('aria-expanded', 'true');
      });
      hydrateDrawer();
      var closeBtn = drawer.querySelector('[data-drawer-close]');
      if (closeBtn) {
        closeBtn.focus();
      }
    }

    function closeDrawer() {
      if (!drawer || !backdrop) {
        return;
      }
      drawer.classList.remove('is-open');
      backdrop.classList.remove('is-open');
      drawer.setAttribute('aria-hidden', 'true');
      openTriggers.forEach(function (btn) {
        btn.setAttribute('aria-expanded', 'false');
      });
      if (lastFocusedEl && typeof lastFocusedEl.focus === 'function') {
        lastFocusedEl.focus();
      }
    }

    function updateItemQuantity(productId, delta) {
      var url = resolveItemUrl(updateTemplate, productId, '/cart/api/update/');
      apiRequest(url, { method: 'POST', body: { delta: delta } })
        .then(renderCartState)
        .catch(function (err) {
          showToast(err.message || 'Could not update quantity.');
        });
    }

    function removeItem(productId) {
      var url = resolveItemUrl(removeTemplate, productId, '/cart/api/remove/');
      apiRequest(url, { method: 'POST', body: {} })
        .then(function (data) {
          renderCartState(data);
          showToast('Removed item from cart.');
        })
        .catch(function (err) {
          showToast(err.message || 'Could not remove item.');
        });
    }

    openTriggers.forEach(function (btn) {
      btn.addEventListener('click', openDrawer);
    });

    closeTriggers.forEach(function (btn) {
      btn.addEventListener('click', closeDrawer);
    });

    if (backdrop) {
      backdrop.addEventListener('click', closeDrawer);
    }

    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && drawer && drawer.classList.contains('is-open')) {
        closeDrawer();
      }
    });

    // Quick-add & Detail add-to-cart forms
    document.querySelectorAll('form[data-quick-add], form[data-detail-add]').forEach(function (form) {
      form.addEventListener('submit', function (event) {
        var apiUrl = form.dataset.apiUrl;
        if (!apiUrl) {
          return;
        }
        event.preventDefault();
        var submitBtn = form.querySelector('button[type="submit"]');
        if (submitBtn) {
          submitBtn.disabled = true;
        }

        var qtyField = form.querySelector('[name="quantity"]');
        var updateField = form.querySelector('[name="update"]');
        var quantity = qtyField ? parseInt(qtyField.value, 10) : 1;
        if (!Number.isFinite(quantity) || quantity < 1) {
          quantity = 1;
        }
        var update = updateField ? updateField.value === 'True' || updateField.value === 'true' : false;

        apiRequest(apiUrl, {
          method: 'POST',
          body: { quantity: quantity, update: update }
        })
          .then(function (data) {
            renderCartState(data);
            showToast('Added to your cart.');
            openDrawer();
          })
          .catch(function (err) {
            showToast(err.message || 'Could not add item to cart.');
          })
          .finally(function () {
            if (submitBtn) {
              submitBtn.disabled = false;
            }
          });
      });
    });

    // Drawer promo code form
    if (drawerCouponForm && drawerCouponInput) {
      drawerCouponForm.addEventListener('submit', function (event) {
        event.preventDefault();
        var code = drawerCouponInput.value.trim();
        apiRequest(couponUrl, { method: 'POST', body: { code: code } })
          .then(function (data) {
            renderCartState(data);
            if (data.coupon_code && data.discount_percent > 0) {
              setCouponFeedback(
                'Applied ' + data.coupon_code + ' (' + data.discount_percent + '% off)!',
                false
              );
            } else {
              setCouponFeedback('Promo code cleared.', false);
            }
          })
          .catch(function (err) {
            if (err.data) {
              renderCartState(err.data);
            }
            setCouponFeedback(err.message || 'Invalid promo code.', true);
          });
      });
    }

    if (drawerCouponClear) {
      drawerCouponClear.addEventListener('click', function () {
        apiRequest(couponUrl, { method: 'POST', body: { code: '' } })
          .then(function (data) {
            renderCartState(data);
            setCouponFeedback('Promo code removed.', false);
          })
          .catch(function (err) {
            setCouponFeedback(err.message || 'Could not clear promo code.', true);
          });
      });
    }

    // Full cart page promo code form
    document.querySelectorAll('form[data-coupon-form]').forEach(function (form) {
      form.addEventListener('submit', function (event) {
        event.preventDefault();
        var actionUrl = form.dataset.couponUrl || couponUrl;
        var input = form.querySelector('input[name="code"]');
        var feedback = form.querySelector('[data-coupon-feedback]');
        var code = input ? input.value.trim() : '';

        apiRequest(actionUrl, { method: 'POST', body: { code: code } })
          .then(function () {
            window.location.reload();
          })
          .catch(function (err) {
            if (feedback) {
              feedback.hidden = false;
              feedback.className = 'alert-error';
              feedback.textContent = err.message || 'Invalid promo code.';
            } else {
              showToast(err.message || 'Invalid promo code.');
            }
          });
      });
    });

    // Clear coupon button on full cart page
    document.querySelectorAll('[data-cart-coupon-clear]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var actionUrl = btn.dataset.couponUrl || couponUrl;
        apiRequest(actionUrl, { method: 'POST', body: { code: '' } })
          .then(function () {
            window.location.reload();
          })
          .catch(function (err) {
            showToast(err.message || 'Could not clear promo code.');
          });
      });
    });

    // Hero promo pill helper
    document.querySelectorAll('[data-copy-code]').forEach(function (pill) {
      pill.addEventListener('click', function () {
        var code = pill.dataset.copyCode;
        if (!code) {
          return;
        }
        if (drawerCouponInput) {
          drawerCouponInput.value = code;
        }
        if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
          navigator.clipboard.writeText(code).catch(function () {});
        }
        showToast('Promo code ' + code + ' ready — apply in your cart!');
      });
    });
  });
})();
