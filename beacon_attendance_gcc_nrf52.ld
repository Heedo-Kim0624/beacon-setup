/* Linker script for nRF52840 with S140 SoftDevice v7.x */

SEARCH_DIR(.)
GROUP(-lgcc -lc -lnosys)

MEMORY
{
  FLASH (rx)  : ORIGIN = 0x27000, LENGTH = 0xd9000
  RAM (rwx)   : ORIGIN = 0x20002ae8, LENGTH = 0x3d518
}

SECTIONS
{
}

INCLUDE "nrf_common.ld"
