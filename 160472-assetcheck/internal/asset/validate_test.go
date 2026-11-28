package asset

import (
	"reflect"
	"sort"
	"testing"
	"time"
)

func TestValidIPv4(t *testing.T) {
	validAddresses := []string{
		"192.168.1.10",
		"10.0.0.1",
		"127.0.0.1",
		"255.255.255.255",
	}

	for _, address := range validAddresses {
		t.Run(address, func(t *testing.T) {
			findings := Validate([]Record{
				{
					AssetID: "ASSET-001",
					Name:    "测试设备",
					IP:      address,
					Owner:   "测试用户",
				},
			}, Options{
				Today: time.Date(2026, 1, 1, 0, 0, 0, 0, time.UTC),
			})

			if hasCode(findings, "BAD_IP") {
				t.Fatalf("expected %q to be accepted as IPv4, findings: %+v", address, findings)
			}
		})
	}
}

func TestInvalidIPv4(t *testing.T) {
	invalidAddresses := []string{
		"192.168.1.999",
		"10.0.0",
		"2001:db8::1",
		"not-an-ip",
		"192.168.01.1",
	}

	for _, address := range invalidAddresses {
		t.Run(address, func(t *testing.T) {
			findings := Validate([]Record{
				{
					AssetID: "ASSET-001",
					Name:    "测试设备",
					IP:      address,
					Owner:   "测试用户",
				},
			}, Options{
				Today: time.Date(2026, 1, 1, 0, 0, 0, 0, time.UTC),
			})

			if !hasCode(findings, "BAD_IP") {
				t.Fatalf("expected %q to produce BAD_IP, findings: %+v", address, findings)
			}
		})
	}
}

func TestValidateExpectedFindingCodes(t *testing.T) {
	records := []Record{
		{
			AssetID:     "SRV-001",
			Name:        "应用服务器",
			Type:        "server",
			IP:          "10.0.0.10",
			MAC:         "00:11:22:33:44:55",
			OS:          "Ubuntu 22.04 LTS",
			Owner:       "张伟",
			WarrantyEnd: "2027-12-31",
			Status:      "in_use",
		},
		{
			AssetID:     "SRV-001",
			Name:        "旧办公电脑",
			Type:        "endpoint",
			IP:          "10.0.0.10",
			MAC:         "00-11-22-33-44-66",
			OS:          "Microsoft Windows 7 Professional",
			Owner:       "李娜",
			WarrantyEnd: "2025-12-31",
			Status:      "in_use",
		},
		{
			AssetID:     "PC-003",
			Name:        "测试电脑",
			Type:        "endpoint",
			IP:          "10.0.0.999",
			MAC:         "00:11:22:33:44:77",
			OS:          "Windows 11 Pro",
			Owner:       "王强",
			WarrantyEnd: "2028-06-30",
			Status:      "idle",
		},
	}

	findings := Validate(records, Options{
		Today: time.Date(2026, 1, 1, 0, 0, 0, 0, time.UTC),
	})

	var actual []string
	for _, finding := range findings {
		actual = append(actual, finding.Code)
	}
	sort.Strings(actual)

	expected := []string{
		"BAD_IP",
		"DUP_ASSET_ID",
		"DUP_IP",
		"EOL_OS",
		"WARRANTY_EXPIRED",
	}
	sort.Strings(expected)

	if !reflect.DeepEqual(actual, expected) {
		t.Fatalf("unexpected finding codes:\nactual:   %v\nexpected: %v\nfindings: %+v", actual, expected, findings)
	}
}

func TestCleanRecordsProduceNoFindings(t *testing.T) {
	records := []Record{
		{
			AssetID:      "SRV-001",
			Name:         "核心应用服务器",
			Type:         "server",
			IP:           "10.0.0.10",
			MAC:          "00:11:22:33:44:55",
			OS:           "Ubuntu 24.04 LTS",
			Owner:        "张伟",
			Department:   "研发部",
			Location:     "机房A",
			PurchaseDate: "2025-01-15",
			WarrantyEnd:  "2028-01-14",
			Status:       "in_use",
		},
		{
			AssetID:      "PC-001",
			Name:         "财务办公电脑",
			Type:         "endpoint",
			IP:           "192.168.1.101",
			MAC:          "00-AA-BB-CC-DD-EE",
			OS:           "Windows 11 Pro",
			Owner:        "李娜",
			Department:   "财务部",
			Location:     "3F办公区",
			PurchaseDate: "2025-06-01",
			WarrantyEnd:  "2028-05-31",
			Status:       "in_use",
		},
	}

	findings := Validate(records, Options{
		Subnets: []string{"10.0.0.0/24", "192.168.1.0/24"},
		Today:   time.Date(2026, 1, 1, 0, 0, 0, 0, time.UTC),
	})

	if len(findings) != 0 {
		t.Fatalf("expected no findings, got: %+v", findings)
	}
}

func hasCode(findings []Finding, code string) bool {
	for _, finding := range findings {
		if finding.Code == code {
			return true
		}
	}
	return false
}
