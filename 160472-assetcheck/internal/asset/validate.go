package asset

import (
	"fmt"
	"net"
	"sort"
	"strings"
	"time"
)

type Record struct {
	AssetID      string `json:"asset_id"`
	Name         string `json:"name"`
	Type         string `json:"type"`
	IP           string `json:"ip"`
	MAC          string `json:"mac"`
	OS           string `json:"os"`
	Owner        string `json:"owner"`
	Department   string `json:"department"`
	Location     string `json:"location"`
	PurchaseDate string `json:"purchase_date"`
	WarrantyEnd  string `json:"warranty_end"`
	Status       string `json:"status"`
}

type Options struct {
	Subnets []string
	Today   time.Time
}

type Finding struct {
	Row      int    `json:"row"`
	AssetID  string `json:"asset_id"`
	Field    string `json:"field"`
	Severity string `json:"severity"`
	Code     string `json:"code"`
	Message  string `json:"message"`
}

var eolOSNames = []string{
	"windows 7",
	"windows 8",
	"windows server 2008",
	"windows server 2012",
	"centos 6",
	"centos 7",
	"ubuntu 16.04",
	"ubuntu 18.04",
}

var allowedStatuses = map[string]struct{}{
	"in_use":  {},
	"idle":    {},
	"repair":  {},
	"retired": {},
}

var allowedTypes = map[string]struct{}{
	"server":   {},
	"network":  {},
	"printer":  {},
	"endpoint": {},
	"other":    {},
}

func Validate(records []Record, opts Options) []Finding {
	var findings []Finding

	subnets := parseSubnets(opts.Subnets)
	today := normalizeDate(opts.Today)

	firstAssetRow := make(map[string]int)
	firstIPRow := make(map[string]int)

	for index, record := range records {
		row := index + 1
		assetID := strings.TrimSpace(record.AssetID)

		requiredFields := []struct {
			name  string
			value string
		}{
			{name: "asset_id", value: record.AssetID},
			{name: "name", value: record.Name},
			{name: "ip", value: record.IP},
			{name: "owner", value: record.Owner},
		}

		for _, field := range requiredFields {
			if strings.TrimSpace(field.value) == "" {
				findings = append(findings, newFinding(
					row,
					assetID,
					field.name,
					"error",
					"MISSING_FIELD",
					fmt.Sprintf("必填字段 %s 不能为空", field.name),
				))
			}
		}

		if assetID != "" {
			if firstRow, exists := firstAssetRow[assetID]; exists {
				findings = append(findings, newFinding(
					row,
					assetID,
					"asset_id",
					"error",
					"DUP_ASSET_ID",
					fmt.Sprintf("资产编号与第 %d 行重复", firstRow),
				))
			} else {
				firstAssetRow[assetID] = row
			}
		}

		ipValue := strings.TrimSpace(record.IP)
		if ipValue != "" {
			ip := net.ParseIP(ipValue)
			if ip == nil || ip.To4() == nil {
				findings = append(findings, newFinding(
					row,
					assetID,
					"ip",
					"error",
					"BAD_IP",
					"IP 地址不是有效的 IPv4 地址",
				))
			} else {
				canonicalIP := ip.To4().String()
				if firstRow, exists := firstIPRow[canonicalIP]; exists {
					findings = append(findings, newFinding(
						row,
						assetID,
						"ip",
						"error",
						"DUP_IP",
						fmt.Sprintf("IP 地址与第 %d 行重复", firstRow),
					))
				} else {
					firstIPRow[canonicalIP] = row
				}

				if len(subnets) > 0 && !ipInAnySubnet(ip, subnets) {
					findings = append(findings, newFinding(
						row,
						assetID,
						"ip",
						"warning",
						"IP_OUT_OF_SUBNET",
						"IP 地址不在允许的子网范围内",
					))
				}
			}
		}

		macValue := strings.TrimSpace(record.MAC)
		if macValue != "" && !isValidMAC48(macValue) {
			findings = append(findings, newFinding(
				row,
				assetID,
				"mac",
				"warning",
				"BAD_MAC",
				"MAC 地址不是有效的 MAC-48 格式",
			))
		}

		validateDateField := func(field, value string) (time.Time, bool) {
			value = strings.TrimSpace(value)
			if value == "" {
				return time.Time{}, false
			}

			parsed, err := time.Parse("2006-01-02", value)
			if err != nil {
				findings = append(findings, newFinding(
					row,
					assetID,
					field,
					"warning",
					"BAD_DATE",
					fmt.Sprintf("%s 必须使用 YYYY-MM-DD 格式", field),
				))
				return time.Time{}, false
			}
			return parsed, true
		}

		validateDateField("purchase_date", record.PurchaseDate)
		if warrantyEnd, valid := validateDateField("warranty_end", record.WarrantyEnd); valid {
			if warrantyEnd.Before(today) {
				findings = append(findings, newFinding(
					row,
					assetID,
					"warranty_end",
					"warning",
					"WARRANTY_EXPIRED",
					"设备保修已到期",
				))
			}
		}

		osValue := strings.ToLower(strings.TrimSpace(record.OS))
		if osValue != "" && containsEOLName(osValue) {
			findings = append(findings, newFinding(
				row,
				assetID,
				"os",
				"warning",
				"EOL_OS",
				"操作系统已停止生命周期支持",
			))
		}

		status := strings.ToLower(strings.TrimSpace(record.Status))
		if status != "" {
			if _, ok := allowedStatuses[status]; !ok {
				findings = append(findings, newFinding(
					row,
					assetID,
					"status",
					"warning",
					"BAD_STATUS",
					"状态必须是 in_use、idle、repair 或 retired",
				))
			}
		}

		assetType := strings.ToLower(strings.TrimSpace(record.Type))
		if assetType != "" {
			if _, ok := allowedTypes[assetType]; !ok {
				findings = append(findings, newFinding(
					row,
					assetID,
					"type",
					"warning",
					"BAD_TYPE",
					"资产类型必须是 server、network、printer、endpoint 或 other",
				))
			}
		}
	}

	sort.SliceStable(findings, func(i, j int) bool {
		if findings[i].Row != findings[j].Row {
			return findings[i].Row < findings[j].Row
		}
		return findings[i].Code < findings[j].Code
	})

	return findings
}

func newFinding(row int, assetID, field, severity, code, message string) Finding {
	return Finding{
		Row:      row,
		AssetID:  assetID,
		Field:    field,
		Severity: severity,
		Code:     code,
		Message:  message,
	}
}

func parseSubnets(values []string) []*net.IPNet {
	subnets := make([]*net.IPNet, 0, len(values))
	for _, value := range values {
		_, subnet, err := net.ParseCIDR(strings.TrimSpace(value))
		if err == nil {
			subnets = append(subnets, subnet)
		}
	}
	return subnets
}

func ipInAnySubnet(ip net.IP, subnets []*net.IPNet) bool {
	for _, subnet := range subnets {
		if subnet.Contains(ip) {
			return true
		}
	}
	return false
}

func normalizeDate(value time.Time) time.Time {
	if value.IsZero() {
		value = time.Now()
	}
	return time.Date(value.Year(), value.Month(), value.Day(), 0, 0, 0, 0, time.UTC)
}

func containsEOLName(osValue string) bool {
	for _, name := range eolOSNames {
		if strings.Contains(osValue, name) {
			return true
		}
	}
	return false
}

func isValidMAC48(value string) bool {
	hasColon := strings.Contains(value, ":")
	hasHyphen := strings.Contains(value, "-")

	if hasColon == hasHyphen {
		return false
	}

	separator := ":"
	if hasHyphen {
		separator = "-"
	}

	parts := strings.Split(value, separator)
	if len(parts) != 6 {
		return false
	}
	for _, part := range parts {
		if len(part) != 2 || !isHexPair(part) {
			return false
		}
	}

	mac, err := net.ParseMAC(value)
	return err == nil && len(mac) == 6
}

func isHexPair(value string) bool {
	for _, char := range value {
		if !((char >= '0' && char <= '9') ||
			(char >= 'a' && char <= 'f') ||
			(char >= 'A' && char <= 'F')) {
			return false
		}
	}
	return true
}
