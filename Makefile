# =============================================================
#  Makefile  –  Build project STP mô phỏng
#  Yêu cầu: OMNeT++ 6.x + INET 4.5 đã được cài đặt
#
#  Sử dụng:
#    make          → build
#    make run      → chạy mô phỏng có GUI (Qtenv)
#    make run-cmd  → chạy không GUI (lấy số liệu)
#    make clean    → dọn dẹp
# =============================================================

# Đường dẫn tới INET 4.5 – chỉnh lại nếu khác
INET_DIR ?= $(HOME)/inet4.5

# Tên project
TARGET = stpsim

# Thư mục
SIMDIR  = simulations
SRCDIR  = src

# Flags cho opp_makemake
MAKEMAKE_FLAGS = \
    -f --deep \
    -I$(INET_DIR)/src \
    -L$(INET_DIR)/src \
    -lINET

.PHONY: all run run-cmd clean makefile

all: makefile
	$(MAKE) -C $(SIMDIR) -f Makefile

# Tạo Makefile từ opp_makemake (chạy 1 lần)
makefile:
	cd $(SIMDIR) && opp_makemake $(MAKEMAKE_FLAGS) \
	    -n $(TARGET) \
	    -P ..

# Chạy có GUI Qtenv
run: all
	cd $(SIMDIR) && ./$(TARGET) -u Qtenv omnetpp.ini

# Chạy không GUI
run-cmd: all
	cd $(SIMDIR) && ./$(TARGET) -u Cmdenv \
	    -c STP_Batch \
	    omnetpp.ini \
	    2>&1 | tee ../results/run.log

clean:
	cd $(SIMDIR) && $(MAKE) clean
	rm -f $(SIMDIR)/Makefile
