# SPDX-License-Identifier: GPL-2.0-only
# The official feed only stages libcups. Other feeds ship a runtime package.
NETDATA_CUPS_MK:=$(file <$(TOPDIR)/feeds/packages/libs/libcups/Makefile)
NETDATA_CUPS_BUILDONLY:=$(findstring BUILDONLY:=1,$(subst $(space),,$(NETDATA_CUPS_MK)))
ifneq ($(NETDATA_CUPS_BUILDONLY),)
PKG_BUILD_DEPENDS+=PACKAGE_netdata-plugin-cups:libcups
# Legacy feeds enable USB and link JPEG/PNG; OpenPrinting core no longer does.
NETDATA_CUPS_DEPENDS:=+zlib $(filter +libpng +libjpeg +libusb-1.0,$(NETDATA_CUPS_MK))
else
NETDATA_CUPS_DEPENDS:=+libcups
endif
$(eval $(call NetdataPlugin,cups,plugin-cups,ENABLE_PLUGIN_CUPS,Printing: CUPS monitoring,$(NETDATA_CUPS_DEPENDS)))
$(eval $(call NetdataPlugin,ipmi,plugin-ipmi,ENABLE_PLUGIN_IPMI,Hardware: local and remote IPMI sensors and event logs,@(aarch64||arm||i386||loongarch64||mips||mips64||mips64el||mipsel||riscv64||x86_64)))

ifneq ($(NETDATA_CUPS_BUILDONLY),)
define Package/netdata-plugin-cups/install
	$(CP) $(PKG_INSTALL_DIR)/plugin-cups/. $(1)/
	$(INSTALL_DIR) $(1)/usr/lib
	$(CP) $(STAGING_DIR)/usr/lib/libcups.so.* $(1)/usr/lib/
endef
endif
