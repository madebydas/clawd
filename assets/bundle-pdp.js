/**
 * J. Queen NY Bundle PDP
 * Handles color/size selection, variant switching, and dynamic pricing
 */

class BundlePDP {
  constructor(container) {
    this.container = container;
    this.productId = container.dataset.productId;
    this.bundleType = container.dataset.bundleType;
    this.discount = parseInt(container.dataset.discount, 10) || 20;

    // DOM Elements
    this.form = container.querySelector('[data-bundle-form]');
    this.variantInput = container.querySelector('[data-variant-input]');
    this.colorOptions = container.querySelectorAll('[data-color-swatch]');
    this.sizeOptions = container.querySelectorAll('[data-size]');
    this.colorLabel = container.querySelector('[data-color-label]');
    this.atcButton = container.querySelector('[data-add-to-cart]');
    this.atcText = container.querySelector('[data-atc-text]');
    this.priceDisplay = container.querySelector('[data-bundle-price]');
    this.hero = container.querySelector('[data-bundle-hero]');
    this.productVisual = container.querySelector('[data-product-visual]');

    // Parse product variants
    const variantsScript = container.querySelector('[data-product-variants]');
    this.variants = variantsScript ? JSON.parse(variantsScript.textContent) : [];

    // Current selections
    this.currentColor = container.querySelector('[data-color-swatch].is-selected')?.dataset.color;
    this.currentSize = container.querySelector('.bundle-size-btn.is-selected')?.dataset.size;

    this.init();
  }

  init() {
    this.bindEvents();
    this.initImageGallery();
  }

  bindEvents() {
    // Color swatch clicks
    this.colorOptions.forEach(swatch => {
      swatch.addEventListener('click', (e) => {
        e.preventDefault();
        if (!swatch.disabled) {
          this.selectColor(swatch.dataset.color);
        }
      });
    });

    // Size button clicks
    this.sizeOptions.forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.preventDefault();
        if (!btn.disabled) {
          this.selectSize(btn.dataset.size);
        }
      });
    });

    // Form submission
    if (this.form) {
      this.form.addEventListener('submit', (e) => {
        e.preventDefault();
        this.addToCart();
      });
    }

    // Keyboard navigation for swatches
    this.colorOptions.forEach((swatch, index) => {
      swatch.addEventListener('keydown', (e) => {
        this.handleSwatchKeyboard(e, index, this.colorOptions);
      });
    });
  }

  initImageGallery() {
    if (!this.productVisual) return;

    const thumbs = this.productVisual.querySelectorAll('[data-image-thumb]');
    const mainImage = this.productVisual.querySelector('.bundle-product-visual__main img');

    if (!mainImage || thumbs.length === 0) return;

    thumbs.forEach(thumb => {
      thumb.addEventListener('click', () => {
        const newSrc = thumb.dataset.imageSrc;
        mainImage.src = newSrc;

        thumbs.forEach(t => t.classList.remove('is-active'));
        thumb.classList.add('is-active');
      });
    });
  }

  handleSwatchKeyboard(e, currentIndex, swatches) {
    let newIndex;

    switch (e.key) {
      case 'ArrowRight':
      case 'ArrowDown':
        e.preventDefault();
        newIndex = (currentIndex + 1) % swatches.length;
        break;
      case 'ArrowLeft':
      case 'ArrowUp':
        e.preventDefault();
        newIndex = (currentIndex - 1 + swatches.length) % swatches.length;
        break;
      default:
        return;
    }

    swatches[newIndex].focus();
    swatches[newIndex].click();
  }

  selectColor(color) {
    this.currentColor = color;

    // Update UI
    this.colorOptions.forEach(swatch => {
      const isSelected = swatch.dataset.color === color;
      swatch.classList.toggle('is-selected', isSelected);
      swatch.setAttribute('aria-pressed', isSelected);
    });

    // Update color label
    if (this.colorLabel) {
      this.colorLabel.textContent = color;
    }

    // Update hero background color
    this.updateHeroColor(color);

    // Update available sizes for this color
    this.updateSizeAvailability();

    // Find matching variant
    this.updateVariant();
  }

  selectSize(size) {
    this.currentSize = size;

    // Update UI
    this.sizeOptions.forEach(btn => {
      btn.classList.toggle('is-selected', btn.dataset.size === size);
    });

    // Find matching variant
    this.updateVariant();
  }

  updateSizeAvailability() {
    this.sizeOptions.forEach(btn => {
      const size = btn.dataset.size;
      const variant = this.variants.find(v =>
        v.option1 === this.currentColor && v.option2 === size
      );

      if (variant) {
        btn.disabled = !variant.available;
        btn.dataset.variantId = variant.id;
      } else {
        btn.disabled = true;
      }
    });
  }

  updateVariant() {
    const variant = this.variants.find(v =>
      v.option1 === this.currentColor && v.option2 === this.currentSize
    );

    if (variant) {
      this.variantInput.value = variant.id;
      this.updatePrice(variant);
      this.updateAvailability(variant);
      this.updateURL(variant);

      // Dispatch custom event for other components
      this.container.dispatchEvent(new CustomEvent('bundle:variant-change', {
        detail: { variant },
        bubbles: true
      }));
    }
  }

  updatePrice(variant) {
    const bundlePrice = variant.price;
    const discountMultiplier = 100 - this.discount;
    const originalPrice = Math.round((bundlePrice * 100) / discountMultiplier);
    const savings = originalPrice - bundlePrice;

    // Update price summary elements
    if (this.priceDisplay) {
      const originalEl = this.priceDisplay.querySelector('[data-original-price]');
      const bundleEl = this.priceDisplay.querySelector('[data-bundle-price-value]');
      const savingsEl = this.priceDisplay.querySelector('[data-savings]');

      if (originalEl) originalEl.textContent = this.formatMoney(originalPrice);
      if (bundleEl) bundleEl.textContent = this.formatMoney(bundlePrice);
      if (savingsEl) savingsEl.textContent = `−${this.formatMoney(savings)}`;

      // Update savings badge
      const badgeEl = this.priceDisplay.querySelector('.bundle-price-summary__badge span');
      if (badgeEl) badgeEl.textContent = `You save ${this.formatMoney(savings)}`;
    }

    // Update hero pricing
    if (this.hero) {
      const heroOriginal = this.hero.querySelector('[data-original-price]');
      const heroBundle = this.hero.querySelector('[data-bundle-price-value]');
      const heroSavings = this.hero.querySelector('[data-savings-badge]');

      if (heroOriginal) heroOriginal.textContent = this.formatMoney(originalPrice);
      if (heroBundle) heroBundle.textContent = this.formatMoney(bundlePrice);
      if (heroSavings) heroSavings.textContent = `Save ${this.formatMoney(savings)}`;
    }

    // Update ATC button
    if (this.atcText && variant.available) {
      this.atcText.textContent = `Add Bundle to Cart — ${this.formatMoney(bundlePrice)}`;
    }
  }

  updateAvailability(variant) {
    const isAvailable = variant.available;

    if (this.atcButton) {
      this.atcButton.disabled = !isAvailable;
    }

    if (this.atcText) {
      if (!isAvailable) {
        this.atcText.textContent = 'Sold Out';
      }
    }
  }

  updateURL(variant) {
    if (!variant || !window.history.replaceState) return;

    const url = new URL(window.location.href);
    url.searchParams.set('variant', variant.id);
    window.history.replaceState({}, '', url.toString());
  }

  updateHeroColor(color) {
    if (!this.hero) return;

    this.hero.dataset.currentColor = color;

    // Also update CSS custom properties for smooth transition
    const colorMap = {
      'Crisp White': { primary: '#FAFAF8', secondary: '#E8E8E4' },
      'Parchment': { primary: '#F5F0E6', secondary: '#E8E0D0' },
      'Almond': { primary: '#E8DFD0', secondary: '#D4C9B8' },
      'Pale Gold': { primary: '#F0E6C8', secondary: '#E0D4B0' }
    };

    const colors = colorMap[color] || colorMap['Crisp White'];
    this.hero.style.setProperty('--hero-color-primary', colors.primary);
    this.hero.style.setProperty('--hero-color-secondary', colors.secondary);
  }

  async addToCart() {
    const variantId = this.variantInput?.value;
    if (!variantId) return;

    // Disable button and show loading state
    if (this.atcButton) this.atcButton.disabled = true;
    if (this.atcText) this.atcText.textContent = 'Adding...';

    try {
      const response = await fetch('/cart/add.js', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json'
        },
        body: JSON.stringify({
          id: parseInt(variantId, 10),
          quantity: 1,
          properties: {
            '_bundle_type': this.bundleType || 'bundle',
            '_bundle_discount': `${this.discount}%`
          }
        })
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.message || 'Add to cart failed');
      }

      const item = await response.json();

      // Dispatch events for cart drawer/notification
      document.dispatchEvent(new CustomEvent('cart:item-added', {
        detail: { item },
        bubbles: true
      }));

      document.dispatchEvent(new CustomEvent('cart:open', { bubbles: true }));

      // Show success state
      if (this.atcText) this.atcText.textContent = 'Added!';

      // Reset button after delay
      setTimeout(() => {
        if (this.atcButton) this.atcButton.disabled = false;
        const variant = this.variants.find(v => v.id === parseInt(variantId, 10));
        if (this.atcText && variant) {
          this.atcText.textContent = `Add Bundle to Cart — ${this.formatMoney(variant.price)}`;
        }
      }, 2000);

    } catch (error) {
      console.error('Add to cart error:', error);

      if (this.atcText) this.atcText.textContent = 'Error - Try Again';
      if (this.atcButton) this.atcButton.disabled = false;

      // Dispatch error event
      document.dispatchEvent(new CustomEvent('cart:error', {
        detail: { error: error.message },
        bubbles: true
      }));
    }
  }

  formatMoney(cents) {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0
    }).format(cents / 100);
  }
}

// Initialize on DOM ready
function initBundlePDP() {
  const bundleContainers = document.querySelectorAll('.bundle-pdp');
  bundleContainers.forEach(container => {
    if (!container.dataset.initialized) {
      new BundlePDP(container);
      container.dataset.initialized = 'true';
    }
  });
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initBundlePDP);
} else {
  initBundlePDP();
}

// Re-initialize on Shopify section reload (Theme Editor)
document.addEventListener('shopify:section:load', (e) => {
  const container = e.target.querySelector('.bundle-pdp');
  if (container) {
    container.dataset.initialized = '';
    new BundlePDP(container);
    container.dataset.initialized = 'true';
  }
});

// Export for external use if needed
if (typeof window !== 'undefined') {
  window.BundlePDP = BundlePDP;
}
