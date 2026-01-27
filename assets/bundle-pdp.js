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

/**
 * Bundle Customizer - Brooklinen Style
 * Handles individual component customization within a bundle
 */
class BundleCustomizer {
  constructor(container) {
    this.container = container;
    this.modal = container.querySelector('[data-customize-modal]');
    this.bundleItems = container.querySelectorAll('[data-bundle-item]');
    this.discount = parseInt(container.dataset.discount, 10) || 20;

    // Modal elements
    this.modalTitle = this.modal?.querySelector('[data-modal-title]');
    this.modalImage = this.modal?.querySelector('[data-modal-image]');
    this.modalSubtitle = this.modal?.querySelector('[data-modal-subtitle]');
    this.colorSwatches = this.modal?.querySelector('[data-color-swatches]');
    this.sizeButtons = this.modal?.querySelector('[data-size-buttons]');
    this.saveButton = this.modal?.querySelector('[data-modal-save]');

    // Current editing state
    this.currentComponent = null;
    this.selectedColor = null;
    this.selectedSize = null;

    // Component data (would be populated from Shopify in production)
    this.componentData = this.getComponentData();

    this.init();
  }

  getComponentData() {
    // Demo component data - in production this would come from Shopify metafields
    return {
      'sheet-set': {
        id: 'sheet-set',
        name: 'Premier Sateen Sheet Set',
        handle: 'premier-sateen-sheet-set',
        basePrice: 14399,
        colors: ['Crisp White', 'Parchment', 'Almond', 'Pale Gold'],
        sizes: ['Twin', 'Full', 'Queen', 'King', 'Cal King'],
        colorHex: {
          'Crisp White': '#FAFAF8',
          'Parchment': '#F5F0E6',
          'Almond': '#E8DFD0',
          'Pale Gold': '#F0E6C8'
        }
      },
      'duvet-set': {
        id: 'duvet-set',
        name: 'Premier Sateen Duvet Set',
        handle: 'premier-sateen-duvet-set',
        basePrice: 15599,
        colors: ['Crisp White', 'Parchment', 'Almond', 'Pale Gold'],
        sizes: ['Full/Queen', 'King/Cal King'],
        colorHex: {
          'Crisp White': '#FAFAF8',
          'Parchment': '#F5F0E6',
          'Almond': '#E8DFD0',
          'Pale Gold': '#F0E6C8'
        }
      },
      'pillows': {
        id: 'pillows',
        name: 'Regency Bed Pillows',
        handle: 'regency-bed-pillow',
        basePrice: 4199,
        colors: ['White'],
        sizes: ['Standard', 'King'],
        colorHex: {
          'White': '#FFFFFF'
        }
      }
    };
  }

  init() {
    if (!this.modal) return;
    this.bindEvents();
  }

  bindEvents() {
    // Customize button clicks
    this.bundleItems.forEach(item => {
      const customizeBtn = item.querySelector('[data-customize-trigger]');
      if (customizeBtn) {
        customizeBtn.addEventListener('click', () => {
          this.openModal(item);
        });
      }
    });

    // Modal close buttons
    this.modal.querySelectorAll('[data-modal-close]').forEach(btn => {
      btn.addEventListener('click', () => this.closeModal());
    });

    // Save button
    if (this.saveButton) {
      this.saveButton.addEventListener('click', () => this.saveSelection());
    }

    // Close on escape
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && this.isOpen()) {
        this.closeModal();
      }
    });

    // Close on backdrop click (already handled by [data-modal-close] on backdrop)
  }

  openModal(bundleItem) {
    const componentId = bundleItem.dataset.componentId;
    const component = this.componentData[componentId];

    if (!component) {
      console.warn('Component data not found:', componentId);
      return;
    }

    this.currentComponent = {
      element: bundleItem,
      id: componentId,
      data: component,
      quantity: parseInt(bundleItem.dataset.quantity, 10) || 1
    };

    // Get current selections from the bundle item
    this.selectedColor = bundleItem.querySelector('[data-component-color]')?.textContent || component.colors[0];
    this.selectedSize = bundleItem.querySelector('[data-component-size]')?.textContent || component.sizes[0];

    // Populate modal
    this.populateModal(component);

    // Show modal
    this.modal.setAttribute('aria-hidden', 'false');
    document.body.classList.add('modal-open');

    // Focus first interactive element
    setTimeout(() => {
      const firstSwatch = this.colorSwatches?.querySelector('button');
      if (firstSwatch) firstSwatch.focus();
    }, 100);
  }

  closeModal() {
    this.modal.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('modal-open');
    this.currentComponent = null;
  }

  isOpen() {
    return this.modal.getAttribute('aria-hidden') === 'false';
  }

  populateModal(component) {
    // Set title
    if (this.modalTitle) {
      this.modalTitle.textContent = component.name;
    }

    // Set subtitle
    if (this.modalSubtitle) {
      this.modalSubtitle.textContent = 'Choose your color and size';
    }

    // Set image placeholder (in production, would use actual product images)
    if (this.modalImage) {
      this.modalImage.innerHTML = `
        <div style="width: 100%; height: 100%; background: linear-gradient(135deg, ${component.colorHex[this.selectedColor] || '#eee'} 0%, #ddd 100%); border-radius: 8px;"></div>
      `;
    }

    // Populate color swatches
    if (this.colorSwatches) {
      this.colorSwatches.innerHTML = component.colors.map(color => `
        <button
          type="button"
          class="bundle-customize-modal__swatch ${color === this.selectedColor ? 'is-selected' : ''}"
          data-color="${color}"
          style="--swatch-color: ${component.colorHex[color] || '#eee'};"
          aria-label="Select ${color}"
          aria-pressed="${color === this.selectedColor}"
        >
          <span class="bundle-customize-modal__swatch-check">
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
              <path d="M3 8L6.5 11.5L13 5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          </span>
        </button>
      `).join('');

      // Bind click events
      this.colorSwatches.querySelectorAll('button').forEach(btn => {
        btn.addEventListener('click', () => this.selectModalColor(btn.dataset.color));
      });
    }

    // Populate size buttons
    if (this.sizeButtons) {
      this.sizeButtons.innerHTML = component.sizes.map(size => `
        <button
          type="button"
          class="bundle-customize-modal__size-btn ${size === this.selectedSize ? 'is-selected' : ''}"
          data-size="${size}"
          aria-pressed="${size === this.selectedSize}"
        >
          ${size}
        </button>
      `).join('');

      // Bind click events
      this.sizeButtons.querySelectorAll('button').forEach(btn => {
        btn.addEventListener('click', () => this.selectModalSize(btn.dataset.size));
      });
    }
  }

  selectModalColor(color) {
    this.selectedColor = color;

    // Update UI
    this.colorSwatches?.querySelectorAll('button').forEach(btn => {
      const isSelected = btn.dataset.color === color;
      btn.classList.toggle('is-selected', isSelected);
      btn.setAttribute('aria-pressed', isSelected);
    });

    // Update modal image color
    if (this.modalImage && this.currentComponent) {
      const colorHex = this.currentComponent.data.colorHex[color] || '#eee';
      this.modalImage.innerHTML = `
        <div style="width: 100%; height: 100%; background: linear-gradient(135deg, ${colorHex} 0%, #ddd 100%); border-radius: 8px;"></div>
      `;
    }
  }

  selectModalSize(size) {
    this.selectedSize = size;

    // Update UI
    this.sizeButtons?.querySelectorAll('button').forEach(btn => {
      const isSelected = btn.dataset.size === size;
      btn.classList.toggle('is-selected', isSelected);
      btn.setAttribute('aria-pressed', isSelected);
    });
  }

  saveSelection() {
    if (!this.currentComponent) return;

    const { element, data, quantity } = this.currentComponent;

    // Update the bundle item display
    const colorEl = element.querySelector('[data-component-color]');
    const sizeEl = element.querySelector('[data-component-size]');
    const originalPriceEl = element.querySelector('[data-component-original]');
    const bundlePriceEl = element.querySelector('[data-component-price]');

    if (colorEl) colorEl.textContent = this.selectedColor;
    if (sizeEl) sizeEl.textContent = this.selectedSize;

    // Calculate new price based on size (demo logic - in production would use variant prices)
    let priceMultiplier = 1;
    if (this.selectedSize.includes('King')) {
      priceMultiplier = 1.15;
    } else if (this.selectedSize === 'Cal King') {
      priceMultiplier = 1.15;
    }

    const originalPrice = Math.round(data.basePrice * priceMultiplier * quantity);
    const discountedPrice = Math.round(originalPrice * (100 - this.discount) / 100);

    if (originalPriceEl) originalPriceEl.textContent = this.formatMoney(originalPrice);
    if (bundlePriceEl) bundlePriceEl.textContent = this.formatMoney(discountedPrice);

    // Update placeholder color
    const placeholder = element.querySelector('.bundle-item__placeholder');
    if (placeholder) {
      const colorHex = data.colorHex[this.selectedColor] || '#eee';
      placeholder.style.background = `linear-gradient(135deg, ${colorHex} 0%, #ddd 100%)`;
    }

    // Dispatch event for tracking
    this.container.dispatchEvent(new CustomEvent('bundle:component-customized', {
      detail: {
        componentId: this.currentComponent.id,
        color: this.selectedColor,
        size: this.selectedSize
      },
      bubbles: true
    }));

    // Update bundle totals
    this.updateBundleTotals();

    // Close modal
    this.closeModal();
  }

  updateBundleTotals() {
    // Sum up all component prices
    let totalOriginal = 0;
    let totalBundle = 0;

    this.bundleItems.forEach(item => {
      const originalText = item.querySelector('[data-component-original]')?.textContent || '$0';
      const bundleText = item.querySelector('[data-component-price]')?.textContent || '$0';

      totalOriginal += this.parseMoney(originalText);
      totalBundle += this.parseMoney(bundleText);
    });

    const savings = totalOriginal - totalBundle;

    // Update hero pricing if exists
    const hero = this.container.querySelector('[data-bundle-hero]');
    if (hero) {
      const heroOriginal = hero.querySelector('[data-original-price]');
      const heroBundle = hero.querySelector('[data-bundle-price-value]');
      const heroSavings = hero.querySelector('[data-savings-badge]');

      if (heroOriginal) heroOriginal.textContent = this.formatMoney(totalOriginal);
      if (heroBundle) heroBundle.textContent = this.formatMoney(totalBundle);
      if (heroSavings) heroSavings.textContent = `Save ${this.formatMoney(savings)}`;
    }

    // Update price summary if exists
    const priceSummary = this.container.querySelector('[data-bundle-price]');
    if (priceSummary) {
      const summaryOriginal = priceSummary.querySelector('[data-original-price]');
      const summaryBundle = priceSummary.querySelector('[data-bundle-price-value]');
      const summarySavings = priceSummary.querySelector('[data-savings]');

      if (summaryOriginal) summaryOriginal.textContent = this.formatMoney(totalOriginal);
      if (summaryBundle) summaryBundle.textContent = this.formatMoney(totalBundle);
      if (summarySavings) summarySavings.textContent = `−${this.formatMoney(savings)}`;
    }

    // Update ATC button
    const atcText = this.container.querySelector('[data-atc-text]');
    if (atcText) {
      atcText.textContent = `Add Bundle to Cart — ${this.formatMoney(totalBundle)}`;
    }
  }

  formatMoney(cents) {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    }).format(cents / 100);
  }

  parseMoney(str) {
    const cleaned = str.replace(/[^0-9.-]/g, '');
    return Math.round(parseFloat(cleaned) * 100) || 0;
  }
}

// Initialize Bundle Customizer
function initBundleCustomizer() {
  const bundleContainers = document.querySelectorAll('.bundle-pdp');
  bundleContainers.forEach(container => {
    if (!container.dataset.customizerInitialized) {
      new BundleCustomizer(container);
      container.dataset.customizerInitialized = 'true';
    }
  });
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initBundleCustomizer);
} else {
  initBundleCustomizer();
}

// Re-initialize on Shopify section reload
document.addEventListener('shopify:section:load', (e) => {
  const container = e.target.querySelector('.bundle-pdp');
  if (container) {
    container.dataset.customizerInitialized = '';
    new BundleCustomizer(container);
    container.dataset.customizerInitialized = 'true';
  }
});

// Export for external use
if (typeof window !== 'undefined') {
  window.BundleCustomizer = BundleCustomizer;
}
